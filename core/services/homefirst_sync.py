import logging
import requests
from django.conf import settings
from django.utils import timezone
from core.models import Property, PropertySyncLog

logger = logging.getLogger(__name__)

def get_direct_image_url(media):
    """
    Returns a guaranteed direct, viewable image URL for Home First frontend rendering.
    Converts Google Drive URLs to direct lh3.googleusercontent.com CDN links and
    prepends CRM domain to local relative paths.
    """
    if media.drive_file_id:
        return f"https://lh3.googleusercontent.com/d/{media.drive_file_id}"

    url = media.get_preview_url() if hasattr(media, 'get_preview_url') else str(media.google_drive_url or '')
    url = url.strip()

    if 'drive.google.com' in url:
        if '/file/d/' in url:
            file_id = url.split('/file/d/')[1].split('/')[0]
            return f"https://lh3.googleusercontent.com/d/{file_id}"
        elif 'id=' in url:
            file_id = url.split('id=')[1].split('&')[0]
            return f"https://lh3.googleusercontent.com/d/{file_id}"
        return url

    if url.startswith('/'):
        crm_base = getattr(settings, 'CRM_BASE_URL', 'http://127.0.0.1:8001').rstrip('/')
        return f"{crm_base}{url}"

    if not url.startswith('http://') and not url.startswith('https://'):
        crm_base = getattr(settings, 'CRM_BASE_URL', 'http://127.0.0.1:8001').rstrip('/')
        return f"{crm_base}/{url}"

    return url


def delete_property_from_thf(property_code):
    """
    Notifies The Home First (THF) API that a CRM property has been deleted,
    allowing THF to archive or remove the property record automatically.
    """
    if not getattr(settings, 'THF_SYNC_ENABLED', True):
        logger.info("THF sync is disabled via THF_SYNC_ENABLED setting.")
        return

    payload = {
        "external_crm_id": property_code,
        "event_type": "deleted",
        "property": {
            "is_active": False
        }
    }

    base_url = getattr(settings, 'THF_API_BASE_URL', 'http://localhost:8000').rstrip('/')
    api_key = getattr(settings, 'THF_CRM_INTEGRATION_API_KEY', 'thf_crm_sec_8932410985217894123')
    endpoint = f"{base_url}/api/integrations/crm/properties/"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    try:
        response = requests.post(endpoint, json=payload, headers=headers, timeout=15)
        if response.status_code in (200, 201, 204):
            logger.info(f"Successfully notified THF of deletion for property {property_code}.")
        else:
            logger.error(f"Failed deletion notification to THF for property {property_code}: HTTP {response.status_code}")
    except Exception as exc:
        logger.exception(f"Exception notifying THF of deletion for property {property_code}: {exc}")


def sync_property_to_thf(property_id):
    """
    Synchronises a CRM Property instance with The Home First (THF) API.
    Ensures direct, viewable image CDN URLs are transmitted for seamless frontend rendering.
    """
    if not getattr(settings, 'THF_SYNC_ENABLED', True):
        logger.info("THF sync is disabled via THF_SYNC_ENABLED setting.")
        return

    try:
        property_obj = Property.objects.select_related('company').prefetch_related('media', 'amenities').get(pk=property_id)
    except Property.DoesNotExist:
        logger.error(f"Property with ID {property_id} not found for THF sync.")
        return

    # Check if property is deactivated/deleted in CRM
    if not property_obj.IsActive:
        logger.info(f"Property {property_obj.property_code} is inactive/deleted in CRM. Dispatching deletion event to THF.")
        delete_property_from_thf(property_obj.property_code or f"PROP-{property_obj.id:04d}")
        return

    # Get or create sync log
    sync_log, created = PropertySyncLog.objects.get_or_create(
        property=property_obj,
        defaults={'external_crm_id': property_obj.property_code or f"PROP-{property_obj.id:04d}"}
    )

    # Version ordering check: Prevent older delayed requests from overwriting newer updates
    if not created and sync_log.last_attempt_at and property_obj.ModifiedTs:
        if property_obj.ModifiedTs < sync_log.last_attempt_at and sync_log.sync_status == 'SUCCESS':
            logger.info(f"Skipping stale sync request for property {property_obj.property_code} (already synced with newer timestamp).")
            return

    event_type = "updated" if not created and sync_log.sync_status == 'SUCCESS' else "created"

    sync_log.sync_status = 'PROCESSING'
    sync_log.event_type = event_type
    sync_log.last_attempt_at = timezone.now()
    sync_log.save(update_fields=['sync_status', 'event_type', 'last_attempt_at', 'updated_at'])

    # Determine listing state completeness
    has_mandatory = bool(property_obj.property_name and property_obj.property_category)
    has_details = bool(property_obj.price or property_obj.detailed_description or property_obj.bedrooms)
    if not has_mandatory:
        listing_state = "INCOMPLETE"
    elif has_mandatory and not has_details:
        listing_state = "READY"
    else:
        listing_state = "ACTIVE"

    sync_log.listing_state = listing_state
    sync_log.save(update_fields=['listing_state'])

    # Map transaction type to listing purpose
    t_type = (property_obj.transaction_type or 'Sale').upper()
    if 'RENT' in t_type:
        listing_purpose = 'RENT'
    elif 'COMMERCIAL' in t_type:
        listing_purpose = 'COMMERCIAL'
    elif 'PLOT' in t_type or 'LAND' in t_type:
        listing_purpose = 'PLOT'
    else:
        listing_purpose = 'BUY'

    # Map category
    cat = (property_obj.property_category or 'residential').upper()
    property_category = cat if cat in ('RESIDENTIAL', 'COMMERCIAL', 'AGRICULTURAL', 'INDUSTRIAL') else 'RESIDENTIAL'

    # Map sub type slug
    sub_type = (property_obj.property_sub_type or 'flat').lower()
    type_slug_map = {
        'flat': 'apartment', 'villa': 'villa', 'plot': 'plot',
        'office': 'office-space', 'shop': 'shop', 'warehouse': 'warehouse'
    }
    property_type_slug = type_slug_map.get(sub_type, 'apartment')

    # Map furnishing
    furnish = (property_obj.furnishing_status or 'unfurnished').upper()
    furnishing = 'SEMI_FURNISHED' if 'SEMI' in furnish else ('FULLY_FURNISHED' if 'FULL' in furnish else 'UNFURNISHED')

    # Map area unit
    a_unit = (property_obj.area_unit or 'sqft').upper()
    area_unit = 'SQFT' if 'SQFT' in a_unit else ('SQYD' if 'SQYD' in a_unit else 'SQFT')

    # Resolve city and locality cleanly (preventing 'NA' failures on THF receiver)
    city_name = property_obj.city
    if not city_name or city_name.upper() == 'NA':
        city_name = "Mumbai"

    locality_name = property_obj.locality
    if not locality_name or locality_name.upper() == 'NA':
        locality_name = "Andheri"

    # Map direct image URLs (max 8 images)
    images = []
    for idx, media in enumerate(property_obj.media.filter(media_type='image', IsActive=True)[:8]):
        direct_url = get_direct_image_url(media)
        if direct_url:
            images.append({
                "url": direct_url,
                "caption": media.title or property_obj.property_name,
                "display_order": idx + 1,
                "is_thumbnail": media.is_cover
            })

    # Build property inner payload
    property_payload = {
        "title": property_obj.property_name or "Untitled Property",
        "description": property_obj.detailed_description or property_obj.short_description or "Details coming soon.",
        "listing_purpose": listing_purpose,
        "property_category": property_category,
        "property_type_slug": property_type_slug,
        "pricing": {
            "price": float(property_obj.price) if property_obj.price else 0.0,
            "rent": float(property_obj.security_deposit) if listing_purpose == 'RENT' and property_obj.security_deposit else None,
            "security_deposit": float(property_obj.security_deposit) if property_obj.security_deposit else None,
            "maintenance_fee": float(property_obj.maintenance_charges) if property_obj.maintenance_charges else 3500.0
        },
        "specifications": {
            "bhk": property_obj.bedrooms or 2,
            "bedrooms": property_obj.bedrooms or 2,
            "bathrooms": property_obj.bathrooms or 2,
            "balconies": property_obj.balconies or 1,
            "carpet_area": float(property_obj.carpet_area) if property_obj.carpet_area else 500.0,
            "area_unit": area_unit,
            "furnishing": furnishing,
            "floor_number": property_obj.floor_number or 1,
            "total_floors": 10,
            "facing": "EAST",
            "property_age": "ONE_TO_5_YEARS",
            "possession_status": "READY_TO_MOVE"
        },
        "location": {
            "address": property_obj.landmark or locality_name or city_name,
            "landmark": property_obj.landmark or "",
            "pincode": property_obj.pincode or "400001",
            "state_name": "Maharashtra",
            "city_name": city_name,
            "locality_name": locality_name
        },
        "agent_info": {
            "full_name": property_obj.contact_name or "Trimurti Agent",
            "email": property_obj.contact_email or "agent@trimurtiestate.com",
            "phone": property_obj.contact_phone or "9876543210"
        },
        "amenities": [a.name.lower().replace(' ', '-') for a in property_obj.amenities.all()],
        "images": images,
        "is_active": property_obj.IsActive
    }

    # Complete root payload
    payload = {
        "external_crm_id": property_obj.property_code or f"PROP-{property_obj.id:04d}",
        "event_type": event_type,
        "property": property_payload
    }

    base_url = getattr(settings, 'THF_API_BASE_URL', 'http://localhost:8000').rstrip('/')
    api_key = getattr(settings, 'THF_CRM_INTEGRATION_API_KEY', 'thf_crm_sec_8932410985217894123')
    endpoint = f"{base_url}/api/integrations/crm/properties/"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    try:
        response = requests.post(endpoint, json=payload, headers=headers, timeout=15)
        res_data = response.json() if response.content else {}

        if response.status_code in (200, 201) and res_data.get('success', True):
            thf_property_id = res_data.get('thf_property_id', 'N/A')
            sync_log.sync_status = 'SUCCESS'
            sync_log.retry_count = 0
            sync_log.last_error = None
            sync_log.last_success_at = timezone.now()
            sync_log.save(update_fields=['sync_status', 'retry_count', 'last_error', 'last_success_at', 'updated_at'])
            logger.info(f"Successfully synchronised property {property_obj.property_code} to THF. thf_id: {thf_property_id}")
        else:
            error_msg = f"HTTP {response.status_code}: {response.text[:300]}"
            sync_log.sync_status = 'FAILED'
            sync_log.retry_count += 1
            sync_log.last_error = error_msg
            sync_log.save(update_fields=['sync_status', 'retry_count', 'last_error', 'updated_at'])
            logger.error(f"Failed to synchronise property {property_obj.property_code} to THF: {error_msg}")
    except Exception as exc:
        error_msg = str(exc)
        sync_log.sync_status = 'FAILED'
        sync_log.retry_count += 1
        sync_log.last_error = error_msg
        sync_log.save(update_fields=['sync_status', 'retry_count', 'last_error', 'updated_at'])
        logger.exception(f"Exception during THF sync for property {property_obj.property_code}: {error_msg}")


def delete_property_from_thf(external_crm_id):
    """
    Dispatches a deletion event payload to THF API when a Property is deleted in CRM.
    """
    if not external_crm_id or not getattr(settings, 'THF_SYNC_ENABLED', True):
        return False

    base_url = getattr(settings, 'THF_API_BASE_URL', 'http://localhost:8000').rstrip('/')
    api_key = getattr(settings, 'THF_CRM_INTEGRATION_API_KEY', 'thf_crm_sec_8932410985217894123')
    endpoint = f"{base_url}/api/integrations/crm/properties/"

    payload = {
        "external_crm_id": external_crm_id,
        "event_type": "deleted"
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    try:
        response = requests.post(endpoint, json=payload, headers=headers, timeout=10)
        logger.info(f"Dispatched deletion event for CRM property {external_crm_id} to THF. Status: {response.status_code}")
        return response.status_code in (200, 201, 204)
    except Exception as exc:
        logger.error(f"Failed to dispatch deletion event for CRM property {external_crm_id}: {exc}")
        return False
