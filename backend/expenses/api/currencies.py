# django drf imports
from rest_framework import viewsets

# models import
from expenses.models import Currency, CurrencyConvert
from expenses.serializers import CurrencyConvertSerializer, CurrencySerializer


class CurrencyViewSet(viewsets.ModelViewSet):
    queryset = Currency.objects.all()
    serializer_class = CurrencySerializer


class CurrencyConvertViewSet(viewsets.ModelViewSet):
    queryset = CurrencyConvert.objects.all()
    serializer_class = CurrencyConvertSerializer
