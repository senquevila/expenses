import { type Lang, usePrefsStore } from "@/_store/prefs.store";

const en = {
  "nav.dashboard": "Dashboard",
  "nav.periods": "Periods",
  "nav.budgets": "Budget",
  "nav.budgetsApp": "Budgets",
  "nav.backToExpenses": "Back to Expenses",
  "nav.accounts": "Accounts",
  "nav.transactions": "Transactions",
  "nav.uploads": "Uploads",
  "nav.loans": "Loans",
  "nav.savings": "Savings",
  "nav.subscriptions": "Subscriptions",
  "nav.associations": "Associations",
  "nav.settings": "Settings",
  "nav.programs": "Programs",
  "programs.title": "Programs",
  "programs.help":
    "Maintenance processes of the backend. Each one runs on the server when you press its button.",
  "programs.run": "Run",
  "programs.running": "Running...",
  "programs.done": "done",
  "programs.confirm": "This program deletes data. Continue?",
  "programs.adminOnly": "Only administrators can run programs.",
  "nav.logout": "Logout",
  "login.username": "Username",
  "login.password": "Password",
  "login.submit": "Sign in",
  "login.loading": "Signing in...",
  "login.failed": "Login failed",
  "login.noAccount": "No account?",
  "login.signup": "Sign up",
  "signup.title": "Create account",
  "signup.email": "Email",
  "signup.submit": "Create account",
  "signup.codeSent": "We sent an 8-digit code to your email.",
  "signup.code": "Verification code",
  "signup.verify": "Verify",
  "signup.resend": "Resend code",
  "signup.resent": "If the account is pending, a new code was sent.",
  "signup.pending":
    "Email verified. An administrator must approve your account before you can sign in.",
  "signup.haveAccount": "Already have an account?",
  "signup.backToLogin": "Back to sign in",
  "settings.title": "Settings",
  "settings.prefs": "Preferences",
  "settings.language": "Language",
  "settings.theme": "Theme",
  "settings.theme.light": "Light",
  "settings.theme.dark": "Dark",
  "settings.theme.system": "System",
  "settings.account": "Account",
  "settings.username": "Username",
  "settings.saveUsername": "Save username",
  "settings.usernameSaved": "Username updated",
  "settings.password": "Change password",
  "settings.currentPassword": "Current password",
  "settings.newPassword": "New password",
  "settings.confirmPassword": "Confirm new password",
  "settings.passwordMismatch": "Passwords do not match",
  "settings.savePassword": "Save password",
  "settings.passwordSaved": "Password updated",
  "settings.backup": "Backup",
  "settings.backupHelp":
    "Download all your data as a JSON file, or restore a previous backup.",
  "settings.download": "Download backup",
  "settings.restore": "Restore backup",
  "settings.restoreConfirm":
    "Restoring replaces ALL current data with the backup. Continue?",
  "settings.restored": "Backup restored",
  "settings.adminOnly": "Only administrators can make or restore backups.",
  "common.error": "Something went wrong",
  "rates.missing":
    "The total counts these currencies 1:1 because they have no exchange rate:",
  "rates.fix": "Fetch the rate in Programs",
  "loans.remaining": "Remaining (approx.)",
  "loans.monthsLeft": "months left",
};

type Key = keyof typeof en;

const es: Record<Key, string> = {
  "nav.dashboard": "Inicio",
  "nav.periods": "Periodos",
  "nav.budgets": "Presupuesto",
  "nav.budgetsApp": "Presupuestos",
  "nav.backToExpenses": "Volver a Gastos",
  "nav.accounts": "Cuentas",
  "nav.transactions": "Transacciones",
  "nav.uploads": "Cargas",
  "nav.loans": "Préstamos",
  "nav.savings": "Ahorros",
  "nav.subscriptions": "Suscripciones",
  "nav.associations": "Asociaciones",
  "nav.settings": "Configuración",
  "nav.programs": "Programas",
  "programs.title": "Programas",
  "programs.help":
    "Procesos de mantenimiento del backend. Cada uno se ejecuta en el servidor al presionar su botón.",
  "programs.run": "Ejecutar",
  "programs.running": "Ejecutando...",
  "programs.done": "listo",
  "programs.confirm": "Este programa borra datos. ¿Continuar?",
  "programs.adminOnly": "Solo los administradores pueden ejecutar programas.",
  "nav.logout": "Cerrar sesión",
  "login.username": "Usuario",
  "login.password": "Contraseña",
  "login.submit": "Ingresar",
  "login.loading": "Ingresando...",
  "login.failed": "No se pudo iniciar sesión",
  "login.noAccount": "¿No tienes cuenta?",
  "login.signup": "Regístrate",
  "signup.title": "Crear cuenta",
  "signup.email": "Correo",
  "signup.submit": "Crear cuenta",
  "signup.codeSent": "Enviamos un código de 8 dígitos a tu correo.",
  "signup.code": "Código de verificación",
  "signup.verify": "Verificar",
  "signup.resend": "Reenviar código",
  "signup.resent": "Si la cuenta está pendiente, se envió un nuevo código.",
  "signup.pending":
    "Correo verificado. Un administrador debe aprobar tu cuenta antes de que puedas ingresar.",
  "signup.haveAccount": "¿Ya tienes cuenta?",
  "signup.backToLogin": "Volver a ingresar",
  "settings.title": "Configuración",
  "settings.prefs": "Preferencias",
  "settings.language": "Idioma",
  "settings.theme": "Tema",
  "settings.theme.light": "Claro",
  "settings.theme.dark": "Oscuro",
  "settings.theme.system": "Sistema",
  "settings.account": "Cuenta",
  "settings.username": "Usuario",
  "settings.saveUsername": "Guardar usuario",
  "settings.usernameSaved": "Usuario actualizado",
  "settings.password": "Cambiar contraseña",
  "settings.currentPassword": "Contraseña actual",
  "settings.newPassword": "Nueva contraseña",
  "settings.confirmPassword": "Confirmar nueva contraseña",
  "settings.passwordMismatch": "Las contraseñas no coinciden",
  "settings.savePassword": "Guardar contraseña",
  "settings.passwordSaved": "Contraseña actualizada",
  "settings.backup": "Respaldo",
  "settings.backupHelp":
    "Descarga todos tus datos en un archivo JSON o restaura un respaldo anterior.",
  "settings.download": "Descargar respaldo",
  "settings.restore": "Cargar respaldo",
  "settings.restoreConfirm":
    "Cargar el respaldo reemplaza TODOS los datos actuales. ¿Continuar?",
  "settings.restored": "Respaldo cargado",
  "settings.adminOnly":
    "Solo los administradores pueden crear o cargar respaldos.",
  "common.error": "Algo salió mal",
  "rates.missing":
    "El total cuenta estas monedas 1:1 porque no tienen tasa de cambio:",
  "rates.fix": "Obtén la tasa en Programas",
  "loans.remaining": "Faltante aprox.",
  "loans.monthsLeft": "meses restantes",
};

const dictionaries = { en, es };

// ponytail: flat dictionary, no plurals/interpolation; switch to next-intl if those are needed
export function useT() {
  const lang = usePrefsStore((s) => s.lang);
  return (key: Key) => dictionaries[lang][key];
}

// Program (backend management command) name -> [title, description].
// Missing entries fall back to the command name and its backend help text.
const programTexts: Record<Lang, Record<string, [string, string]>> = {
  en: {
    apply_associations: [
      "Apply associations",
      "Re-assign transactions in active periods to the account of the association whose token they contain.",
    ],
    disable_completed_loans: [
      "Disable completed loans",
      "Deactivate loans whose end date has passed.",
    ],
    fetch_dollar_rate: [
      "Fetch dollar rate",
      "Fetch today's USD exchange rate (skipped if it already exists).",
    ],
    populate_local_amount: [
      "Recalculate local amounts",
      "Recalculate each transaction's amount in the local currency.",
    ],
    recalculate_identifiers: [
      "Recalculate identifiers",
      "Recalculate transaction identifiers to a uniform canonical hash.",
    ],
    refresh_account_usage: [
      "Refresh account order",
      "Re-rank accounts by usage (then name) for the transaction form.",
    ],
    refresh_period_total: [
      "Refresh period totals",
      "Recalculate each period's total from its transactions.",
    ],
    remove_duplicate_transactions: [
      "Remove duplicate transactions",
      "Find duplicate transactions and delete all but the oldest one.",
    ],
    remove_empty_uploads: [
      "Remove empty uploads",
      "Delete uploads that have no transactions.",
    ],
  },
  es: {
    apply_associations: [
      "Aplicar asociaciones",
      "Reasigna las transacciones de los periodos activos a la cuenta de la asociación cuyo texto contienen.",
    ],
    disable_completed_loans: [
      "Desactivar préstamos completados",
      "Desactiva los préstamos cuya fecha de fin ya pasó.",
    ],
    fetch_dollar_rate: [
      "Obtener tasa del dólar",
      "Obtiene la tasa de cambio del USD de hoy (se omite si ya existe).",
    ],
    populate_local_amount: [
      "Recalcular montos locales",
      "Recalcula el monto de cada transacción en la moneda local.",
    ],
    recalculate_identifiers: [
      "Recalcular identificadores",
      "Recalcula los identificadores de las transacciones con un hash uniforme.",
    ],
    refresh_account_usage: [
      "Actualizar orden de cuentas",
      "Reordena las cuentas por uso (y luego por nombre) en el formulario de transacciones.",
    ],
    refresh_period_total: [
      "Actualizar totales de periodos",
      "Recalcula el total de cada periodo a partir de sus transacciones.",
    ],
    remove_duplicate_transactions: [
      "Eliminar transacciones duplicadas",
      "Busca transacciones duplicadas y borra todas menos la más antigua.",
    ],
    remove_empty_uploads: [
      "Eliminar cargas vacías",
      "Borra las cargas que no tienen transacciones.",
    ],
  },
};

const humanize = (name: string) =>
  name.replaceAll("_", " ").replace(/^\w/, (c) => c.toUpperCase());

export function useProgramText() {
  const lang = usePrefsStore((s) => s.lang);
  return (name: string, backendHelp: string) =>
    programTexts[lang][name] ?? [humanize(name), backendHelp];
}
