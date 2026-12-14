<script setup>
import { onMounted, ref } from 'vue'

const announcements = ref(null)
const error = ref('')

async function loadAnnouncements() {
  try {
    const response = await fetch('/api/announcements/')

    if (!response.ok) {
      throw new Error('Не удалось загрузить объявления.')
    }

    const data = await response.json()

    if (!Array.isArray(data)) {
      throw new Error('Сервер вернул некорректный список объявлений.')
    }

    announcements.value = data
  } catch (err) {
    error.value =
      err instanceof Error
        ? err.message
        : 'Не удалось загрузить объявления.'
    announcements.value = []
  }
}

onMounted(loadAnnouncements)
</script>

<template>
  <section
    v-if="announcements?.length"
    class="content-block-vertical"
  >
    <span
      class="header"
      style="color: var(--burgundi)"
    >
      !ОБЪЯВЛЕНИЯ!
    </span>

    <article
      v-for="announcement in announcements"
      :key="announcement.id"
      class="content-block-vertical"
    >
      <span class="aheader" style="color: var(--charcoal)">
        {{ announcement.title }}
      </span>

      <span class="basic" style="color: var(--charcoal)">
        {{ announcement.content }}
      </span>
    </article>
  </section>

  <span v-else-if="error" class="basic" role="alert">
    {{ error }}
  </span>
</template>