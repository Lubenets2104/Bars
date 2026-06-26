export function formatFileSize(bytes: number): string {
  if (bytes === 0) return '0 Б'

  const units = ['Б', 'КБ', 'МБ', 'ГБ']
  const index = Math.floor(Math.log(bytes) / Math.log(1024))
  const value = bytes / Math.pow(1024, index)

  return `${value.toFixed(value >= 10 ? 0 : 1)} ${units[index]}`
}

export function formatDate(isoDate: string): string {
  return new Intl.DateTimeFormat('ru-RU', {
    day: '2-digit',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  }).format(new Date(isoDate))
}

export function statusLabel(status: string): string {
  const labels: Record<string, string> = {
    uploaded: 'Загружен',
    processing: 'Индексируется',
    ready: 'Готов',
    error: 'Ошибка',
  }

  return labels[status] ?? status
}
