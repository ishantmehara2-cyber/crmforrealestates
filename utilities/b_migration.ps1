# PowerShell Script to migrate from scratch
# .\utilities\b_migration.ps1
# Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
# python -m pip install pandas
# pip install openpyxl
# python manage.py shell
# from core.models import Assignment, UserMaster
# user = UserMaster.objects.get(Email='youremail@domain.com')
# print([f.name for f in Assignment._meta.fields])

# pip install django-cron
# python manage.py shell
# from raw.models import RawDataSource

# RawDataSource.objects.create(SourceTitle='Purchased Dataset', SourceType='PURCHASED')
# RawDataSource.objects.create(SourceTitle='Visiting Cards', SourceType='VISITING_CARD')
# RawDataSource.objects.create(SourceTitle='Import Export Dump', SourceType='IMPORT_EXPORT')
# RawDataSource.objects.create(SourceTitle='Association Records', SourceType='ASSOCIATION')
# RawDataSource.objects.create(SourceTitle='Research Leads', SourceType='RESEARCH')
# RawDataSource.objects.create(SourceTitle='Joint Events', SourceType='JOINT_EVENTS')
# python manage.py migrate core 0012_chamber_alphadata_chamber --fake

echo "=================Project================="
python manage.py makemigrations
python manage.py migrate
echo "=================core================="
python manage.py makemigrations core
python manage.py migrate core
