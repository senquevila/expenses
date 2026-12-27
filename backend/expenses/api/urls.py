# Django Imports
from django.urls import include, path

# DRF imports
from rest_framework.authtoken.views import obtain_auth_token
from rest_framework.routers import DefaultRouter

# Model Imports
from budgets.api import BudgetViewSet
from expenses import api as api_views

router = DefaultRouter()
router.register(r"budgets", BudgetViewSet, basename="api-budgets")
router.register(r"savings_accounts", api_views.SavingsAccountViewSet, basename="api-savings-accounts")
router.register(r"accounts", api_views.AccountViewSet, basename="api-accounts")
router.register(r"currencies", api_views.CurrencyViewSet, basename="api-currencies")
router.register(r"currency_converts", api_views.CurrencyConvertViewSet, basename="api-currency_converts")
router.register(r"loans", api_views.LoanViewSet, basename="api-loans")
router.register(r"periods", api_views.PeriodViewSet, basename="api-periods")
router.register(r"subscriptions", api_views.SubscriptionViewSet, basename="api-subscriptions")
router.register(r"transactions", api_views.TransactionViewSet, basename="api-expenses")
router.register(r"upload_templates", api_views.UploadTemplateViewSet, basename="api-upload-templates")
router.register(r"uploads", api_views.UploadViewSet, basename="api-uploads")
router.register(r"associations", api_views.AccountAssociationViewSet, basename="api-account_assoc")
router.register(r"program_transactions", api_views.ProgramTransactionViewSet, basename="api-program-transactions")

urlpatterns = [
    path("", include(router.urls)),
    path("auth/login/", obtain_auth_token, name="api-auth-login"),
    path("auth/logout/", api_views.logout_view, name="api-auth-logout"),
    path("auth/me/", api_views.me_view, name="api-auth-me"),
    path("auth/signup/", api_views.signup_view, name="api-auth-signup"),
    path("auth/verify/", api_views.verify_email_view, name="api-auth-verify"),
    path("auth/resend/", api_views.resend_code_view, name="api-auth-resend"),
    path("auth/password/", api_views.password_view, name="api-auth-password"),
    path("backup/", api_views.backup_view, name="api-backup"),
    path("programs/", api_views.programs_view, name="api-programs"),
    path("programs/<str:name>/run/", api_views.run_program_view, name="api-program-run"),
]
