import axios from 'axios'

import { SERVER } from '@/config'

// Instance axios partagée pour tous les appels à l'API back-end
const api = axios.create({ baseURL: SERVER })

export default api
