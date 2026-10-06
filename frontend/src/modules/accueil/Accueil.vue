<script setup>
import { onMounted, ref } from 'vue'

import api from '@/core/api'

const etat = ref('…')

onMounted(async () => {
  try {
    const { data } = await api.get('/')
    etat.value = data.status
  } catch (err) {
    etat.value = 'injoignable'
  }
})
</script>

<template>
  <main>
    <h1>Intranet</h1>
    <p>API : {{ etat }}</p>
  </main>
</template>
