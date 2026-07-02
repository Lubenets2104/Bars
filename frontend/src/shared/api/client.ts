const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api'
const WS_VOICE_URL = import.meta.env.VITE_WS_VOICE_URL ?? 'ws://localhost:8000/ws/voice'

export const apiConfig = {
  API_BASE_URL,
  WS_VOICE_URL,
}

export async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
    ...options,
  })

  if (!response.ok) {
    throw new Error(`API error: ${response.status}`)
  }

  return response.json() as Promise<T>
}
