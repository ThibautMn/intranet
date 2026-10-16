<script setup>
import AvecOutils from '@/components/AvecOutils.vue'
import DernieresMaj from '@/components/DernieresMaj.vue'
import ListeBreves from '@/components/ListeBreves.vue'
</script>

<template>
  <AvecOutils>
    <ListeBreves depot="index" />
    <template #droite>
      <DernieresMaj />
    </template>
  </AvecOutils>
</template>
