# tradingbot/admin.py
from django.contrib import admin
from .models import ExchangeConnection, DcaBot, DcaDeal, DcaDealOrder

@admin.register(ExchangeConnection)
class ExchangeConnectionAdmin(admin.ModelAdmin):
    list_display = ('user', 'exchange_name', 'is_active', 'created_at')
    list_filter = ('exchange_name', 'is_active')
    search_fields = ('user__username',)

@admin.register(DcaBot)
class DcaBotAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'pair', 'status', 'created_at')
    list_filter = ('status', 'mode', 'strategy')
    search_fields = ('name', 'pair', 'user__username')

# Similarly for DcaDeal and DcaDealOrder

admin.site.register(DcaDeal)
admin.site.register(DcaDealOrder)