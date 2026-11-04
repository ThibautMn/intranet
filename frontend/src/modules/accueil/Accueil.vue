<script setup>
import AvecOutils from '@/components/AvecOutils.vue'
import DernieresMaj from '@/components/DernieresMaj.vue'
import EncartCapsule from '@/modules/capsules/EncartCapsule.vue'
import ListeBreves from '@/components/ListeBreves.vue'
</script>

<template>
  <AvecOutils>
    <EncartCapsule />
    <ListeBreves />
    <template #gauche>
      <DernieresMaj />
    </template>
  </AvecOutils>
</template>
