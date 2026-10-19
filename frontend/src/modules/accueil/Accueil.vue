<script setup>
import AvecOutils from '@/components/AvecOutils.vue'
import DernieresMaj from '@/components/DernieresMaj.vue'
import EncartCapsule from '@/components/EncartCapsule.vue'
import ListeBreves from '@/components/ListeBreves.vue'
</script>

<template>
  <AvecOutils>
    <EncartCapsule />
    <ListeBreves depot="index">
      <template #ajout>
        <Button as="router-link" icon="pi pi-plus" label="Ajouter une page" size="small" :to="{ name: 'edition-page' }" />
      </template>
    </ListeBreves>
    <template #droite>
      <DernieresMaj />
    </template>
  </AvecOutils>
</template>
