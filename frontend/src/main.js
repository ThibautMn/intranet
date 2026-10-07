import { createApp } from 'vue'
import { createPinia } from 'pinia'

import PrimeVue, { defaultOptions } from 'primevue/config'
import ToastService from 'primevue/toastservice'
import ConfirmationService from 'primevue/confirmationservice'
import Tooltip from 'primevue/tooltip'

import Button from 'primevue/button'
import InputText from 'primevue/inputtext'
import Password from 'primevue/password'
import Checkbox from 'primevue/checkbox'
import Textarea from 'primevue/textarea'
import Select from 'primevue/select'
import Dialog from 'primevue/dialog'
import FileUpload from 'primevue/fileupload'
import DataTable from 'primevue/datatable'
import Column from 'primevue/column'
import Tabs from 'primevue/tabs'
import TabList from 'primevue/tablist'
import Tab from 'primevue/tab'
import TabPanels from 'primevue/tabpanels'
import TabPanel from 'primevue/tabpanel'
import Toast from 'primevue/toast'
import ConfirmDialog from 'primevue/confirmdialog'
import Message from 'primevue/message'
import Divider from 'primevue/divider'
import ProgressBar from 'primevue/progressbar'
import ProgressSpinner from 'primevue/progressspinner'

import 'primeicons/primeicons.css'
import './assets/style.css'

import App from './App.vue'
import router from './router/router'
import theme from './core/theme'

// libellés des composants PrimeVue (le reste garde les valeurs par défaut)
const locale = {
  ...defaultOptions.locale,
  accept: 'Oui',
  reject: 'Non',
  choose: 'Choisir',
  upload: 'Envoyer',
  cancel: 'Annuler',
  emptyMessage: 'Aucun élément',
  aria: { ...defaultOptions.locale.aria, close: 'Fermer' }
}

const app = createApp(App)

app.use(createPinia())
app.use(router)
app.use(PrimeVue, {
  locale,
  theme: {
    preset: theme,
    // pas de mode sombre ; styles PrimeVue dans une couche CSS, pour que les
    // règles de l'application l'emportent toujours sur celles du thème
    options: { darkModeSelector: 'none', cssLayer: { name: 'primevue' } }
  }
})
app.use(ToastService)
app.use(ConfirmationService)
app.directive('tooltip', Tooltip)

const composants = {
  Button, InputText, Password, Checkbox, Textarea, Select, Dialog, FileUpload, DataTable, Column,
  Tabs, TabList, Tab, TabPanels, TabPanel, Toast, ConfirmDialog, Message, Divider, ProgressBar, ProgressSpinner
}
Object.entries(composants).forEach(([nom, composant]) => app.component(nom, composant))

app.mount('#app')
