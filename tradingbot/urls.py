# tradingbot/urls.py
from django.urls import path
from rest_framework.routers import DefaultRouter
from . import views


router = DefaultRouter()
router.register(r'exchange-connections', views.ExchangeConnectionViewSet, basename='exchangeconnection')
router.register(r'dca-bots', views.DcaBotViewSet, basename='dcabot')
router.register(r'dca-deals', views.DcaDealViewSet, basename='dcadeal')
router.register(r'dca-orders', views.DcaDealOrderViewSet, basename='dcaorder')

urlpatterns = router.urls