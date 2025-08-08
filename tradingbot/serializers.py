# tradingbot/serializers.py
from rest_framework import serializers
from .models import ExchangeConnection, DcaBot, DcaDeal, DcaDealOrder

class ExchangeConnectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExchangeConnection
        fields = ['id', 'exchange_name', 'testnet', 'created_at', 'is_active']
        read_only_fields = ['created_at']

class DcaBotSerializer(serializers.ModelSerializer):
    class Meta:
        model = DcaBot
        fields = '__all__'
        read_only_fields = ['status', 'created_at', 'updated_at']

class DcaDealSerializer(serializers.ModelSerializer):
    class Meta:
        model = DcaDeal
        fields = '__all__'
        read_only_fields = ['start_time', 'end_time']

class DcaDealOrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = DcaDealOrder
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at', 'closed_at']