import { readonly, ref } from 'vue'

let currentAudio: HTMLAudioElement | null = null
const currentAudioUrlState = ref<string | null>(null)

export const currentAudioUrl = readonly(currentAudioUrlState)

export function stopAudio() {
  if (!currentAudio) return
  currentAudio.pause()
  currentAudio.currentTime = 0
  currentAudio = null
  currentAudioUrlState.value = null
}

export function playSingletonAudio(url?: string | null) {
  if (!url || typeof Audio === 'undefined') return

  stopAudio()
  const audio = new Audio(url)
  audio.preload = 'auto'
  currentAudio = audio
  currentAudioUrlState.value = url

  const clearIfCurrent = () => {
    if (currentAudio !== audio) return
    stopAudio()
  }

  audio.onended = clearIfCurrent
  audio.onerror = clearIfCurrent

  void audio.play().catch(() => {
    clearIfCurrent()
  })
}
