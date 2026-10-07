<script setup>
import ListeBreves from '@/components/ListeBreves.vue'

defineProps({
  depot: { type: String, required: true }
})
</script>

<template>
  <ListeBreves :depot="depot" />
</template>
