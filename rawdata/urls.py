from django.urls import path
from . import views
from .views import (RawDataListView, RawDataDetailView, 
                   AlphaDataFromRawCreateView, link_alpha_to_raw)

app_name = 'raw'

urlpatterns = [
    path('success/<str:strpath>/', views.success, name='success'),
    path('rawdata/', views.rawdata_list, name='rawdata_list'),
    path('salesmanagerandmssociationchamberdata/', views.salesmanagerandmssociationchamberdata_list, name='rawdata-list'),
    path('salesmanagerandmssociationchamberdata/<int:pk>/', views.salesmanagerandmssociationchamberdata_detail, name='rawdata-detail'),
    path('move-to-alphadata/', views.move_rawdata_to_alphadata, name='move_to_alphadata'),
    path('utility-uploads/', views.utility_file_upload_list, name='utilityfileupload_list'),
    path('utility-uploads/add/', views.utility_file_upload_add, name='utilityfileupload_add'),
    path('utilityfileupload/view/<int:pk>/', views.utility_file_upload_view, name='utilityfileupload_view'),
    path('salesmanagerandmssociationchamberdata/<int:pk>/', 
         views.salesmanagerandmssociationchamberdata_detail, 
         name='salesmanagerandmssociationchamberdata_detail'),
    path('', RawDataListView.as_view(), name='rawdata-list'),
    path('<int:pk>/', RawDataDetailView.as_view(), name='rawdata-detail'),
    path('<int:raw_data_id>/create-alpha/', 
         AlphaDataFromRawCreateView.as_view(), name='create-alpha-from-raw'),
    path('link-alpha/', link_alpha_to_raw, name='link-alpha-to-raw'),
]
