<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount, nextTick, watch } from 'vue'
import MessageBubble from '@/components/chat/MessageBubble.vue'
import type { Colleague, DirectMessage, UploadFileSettings } from '@/shared/types'
import { backendApi } from '@/shared/api/backendApi'
import { mockApi } from '@/shared/api/mockApi'
import { useAuthStore } from '@/shared/stores/auth.store'
import { useFilesStore } from '@/shared/stores/files.store'

const authStore = useAuthStore()
const filesStore = useFilesStore()
const selectedEmployee = ref<Colleague | null>(null)
const messageText = ref('')
const messages = ref<DirectMessage[]>([])
const isSending = ref(false)
const colleagues = ref<Colleague[]>([])
const isLoading = ref(false)
const searchQuery = ref('')
const attachInputRef = ref<HTMLInputElement | null>(null)
const isAttaching = ref(false)
const attachError = ref('')
const pinnedIds = ref<string[]>([])
let pollTimer: ReturnType<typeof setInterval> | null = null

// Загрузка/сохранение закреплённых
function loadPinned() {
  try {
    const raw = localStorage.getItem('bars.pinnedChats')
    if (raw) pinnedIds.value = JSON.parse(raw)
  } catch {
    // ignore
  }
}

function savePinned() {
  try {
    localStorage.setItem('bars.pinnedChats', JSON.stringify(pinnedIds.value))
  } catch {
    // ignore
  }
}

function togglePin(employeeId: string) {
  const idx = pinnedIds.value.indexOf(employeeId)
  if (idx === -1) {
    pinnedIds.value.push(employeeId)
  } else {
    pinnedIds.value.splice(idx, 1)
  }
  savePinned()
}

const isPinned = (id: string) => pinnedIds.value.includes(id)

// Поиск и фильтрация
const filteredColleagues = computed(() => {
  const query = searchQuery.value.trim().toLowerCase()
  let list = colleagues.value
  if (query) {
    list = list.filter(c =>
      c.name.toLowerCase().includes(query) ||
      c.role.toLowerCase().includes(query) ||
      c.department.toLowerCase().includes(query)
    )
  }
  // Сортировка: сначала закрепленные
  const pinned = list.filter(c => pinnedIds.value.includes(c.id))
  const unpinned = list.filter(c => !pinnedIds.value.includes(c.id))
  return [...pinned, ...unpinned]
})

const pinnedColleagues = computed(() => {
  return filteredColleagues.value.filter(c => pinnedIds.value.includes(c.id))
})

const unpinnedColleagues = computed(() => {
  return filteredColleagues.value.filter(c => !pinnedIds.value.includes(c.id))
})

async function loadColleagues() {
  try {
    const users = await backendApi.getUsers()
    colleagues.value = users
      .filter((u) => u.id !== authStore.userId)
      .map((u) => ({
        id: u.id,
        name: u.name,
        role: u.roleLabel || u.role,
        department: u.department,
      }))
  } catch {
    // Backend недоступен — показываем демо-список коллег, как в остальных разделах.
    try {
      colleagues.value = await mockApi.getColleagues()
    } catch {
      colleagues.value = []
    }
  }
}

async function loadMessages(employeeId: string, options: { silent?: boolean } = {}) {
  const { silent = false } = options
  // Пока уходит сообщение, фоновое обновление может затереть оптимистичную
  // строку и ответ сервера потеряется до следующего опроса.
  if (silent && isSending.value) return
  if (!silent) isLoading.value = true

  try {
    const chatMessages = await backendApi.getDirectMessages(employeeId, authStore.userId)
    if (selectedEmployee.value?.id !== employeeId) return
    const next = chatMessages.map((m) => ({
      id: m.id,
      employeeId,
      senderId: m.role === 'user' ? authStore.userId : employeeId,
      text: m.text,
      createdAt: m.createdAt,
    }))

    const changed = next.length !== messages.value.length
      || next.some((m, i) => m.id !== messages.value[i]?.id)
    if (!changed && silent) return

    const shouldStickToEnd = !silent || isNearBottom()
    messages.value = next
    if (shouldStickToEnd) {
      await nextTick()
      scrollToEnd()
    }
  } catch {
    if (!silent) messages.value = []
  } finally {
    if (!silent) isLoading.value = false
  }
}

function selectEmployee(employee: Colleague) {
  selectedEmployee.value = employee
  loadMessages(employee.id)
}

async function sendMessage() {
  const text = messageText.value.trim()
  if (!text || !selectedEmployee.value || isSending.value) return

  isSending.value = true
  
  const newMessage: DirectMessage = {
    id: `msg-${Date.now()}`,
    employeeId: selectedEmployee.value.id,
    senderId: authStore.userId,
    text,
    createdAt: new Date().toISOString(),
  }

  messages.value.push(newMessage)
  messageText.value = ''
  await nextTick()
  scrollToEnd()

  try {
    const sent = await backendApi.sendDirectMessage(text, selectedEmployee.value.id, authStore.userId)
    // Replace the optimistic message with the real one
    const idx = messages.value.findIndex((m) => m.id === newMessage.id)
    if (idx !== -1) {
      messages.value[idx] = {
        id: sent.id,
        employeeId: selectedEmployee.value!.id,
        senderId: authStore.userId,
        text: sent.text,
        createdAt: sent.createdAt,
      }
    }
  } catch {
    // Remove failed message
    const idx = messages.value.findIndex((m) => m.id === newMessage.id)
    if (idx !== -1) messages.value.splice(idx, 1)
  } finally {
    isSending.value = false
  }
}

async function attachFiles(event: Event) {
  const input = event.target as HTMLInputElement
  const files = Array.from(input.files ?? [])
  input.value = ''
  const employee = selectedEmployee.value
  if (!files.length || !employee || isAttaching.value) return

  isAttaching.value = true
  attachError.value = ''

  try {
    // Файл загружается в личный раздел отправителя с доступом «по списку»,
    // поэтому у собеседника он появляется в «Полученных».
    const settings: UploadFileSettings[] = files.map(() => ({
      access: 'shared',
      sharedWith: [employee.name],
      sharedWithIds: [employee.id],
      scope: 'personal',
    }))
    await backendApi.uploadFiles(files, settings, authStore.userId)

    for (const file of files) {
      const sent = await backendApi.sendDirectMessage(
        `Прикрепил файл «${file.name}» — он уже доступен вам в разделе «Полученные».`,
        employee.id,
        authStore.userId,
      )
      messages.value.push({
        id: sent.id,
        employeeId: employee.id,
        senderId: authStore.userId,
        text: sent.text,
        createdAt: sent.createdAt,
      })
    }
    await nextTick()
    scrollToEnd()
    // Файл появился в «Личных» у отправителя и в «Полученных» у коллеги —
    // обновляем раздел документов, чтобы счётчики не отставали.
    void filesStore.loadInitialData()
  } catch {
    attachError.value = 'Не удалось прикрепить файл: сервер недоступен. Попробуйте ещё раз позже.'
  } finally {
    isAttaching.value = false
  }
}

const messagesPanelRef = ref<HTMLElement | null>(null)

function scrollToEnd() {
  const panel = messagesPanelRef.value
  if (panel) panel.scrollTop = panel.scrollHeight
}

function isNearBottom() {
  const panel = messagesPanelRef.value
  if (!panel) return true
  return panel.scrollHeight - panel.scrollTop - panel.clientHeight < 80
}

function stopPolling() {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

onMounted(async () => {
  loadPinned()
  await loadColleagues()
})

onBeforeUnmount(stopPolling)

watch(selectedEmployee, (newEmp) => {
  stopPolling()
  if (newEmp) {
    pollTimer = setInterval(() => loadMessages(newEmp.id, { silent: true }), 5000)
  }
})
</script>

<template>
  <div class="messages-layout">
    <aside class="employees-sidebar">
      <div class="employees-header">
        <h3>Сотрудники</h3>
        <div class="search-box">
          <svg class="search-icon" viewBox="0 0 20 20" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" aria-hidden="true">
            <circle cx="9" cy="9" r="5.5" />
            <path d="m13.5 13.5 3.5 3.5" />
          </svg>
          <input
            v-model="searchQuery"
            type="text"
            placeholder="Поиск..."
            autocomplete="off"
          />
        </div>
      </div>

      <!-- Закреплённые -->
      <template v-if="pinnedColleagues.length">
        <div class="pinned-section">
          <div class="section-title">Закреплённые</div>
          <div
            v-for="employee in pinnedColleagues"
            :key="employee.id"
            class="employee-item employee-item--pinned"
            :class="{ 'employee-item--active': selectedEmployee?.id === employee.id }"
            role="button"
            tabindex="0"
            @click="selectEmployee(employee)"
            @keydown.enter.prevent="selectEmployee(employee)"
          >
            <button
              type="button"
              class="pin-button"
              :class="{ 'pin-button--pinned': isPinned(employee.id) }"
              @click.stop="togglePin(employee.id)"
              :title="isPinned(employee.id) ? 'Открепить' : 'Закрепить'"
            >
              <svg viewBox="0 0 16 16" width="12" height="12" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9.5 1.5 14.5 6.5 13 8l-.5-.5-3 3V14l-1.5 1.5-2.5-4-4-2.5L3 7.5h3.5l3-3L9 4z"/></svg>
            </button>
            <div class="employee-avatar">
              {{ employee.name.charAt(0).toUpperCase() }}
            </div>
            <div class="employee-info">
              <div class="employee-name">{{ employee.name }}</div>
              <div class="employee-role">{{ employee.role }}</div>
            </div>
          </div>
        </div>
      </template>

      <!-- Остальные -->
      <div class="employees-list" :class="{ 'employees-list--no-pinned': !pinnedColleagues.length }">
        <div v-if="unpinnedColleagues.length" class="section-title">Остальные</div>
        <div
          v-for="employee in unpinnedColleagues"
          :key="employee.id"
          class="employee-item"
          :class="{ 'employee-item--active': selectedEmployee?.id === employee.id }"
          role="button"
          tabindex="0"
          @click="selectEmployee(employee)"
          @keydown.enter.prevent="selectEmployee(employee)"
        >
          <button
            type="button"
            class="pin-button"
            :class="{ 'pin-button--pinned': isPinned(employee.id) }"
            @click.stop="togglePin(employee.id)"
            :title="isPinned(employee.id) ? 'Открепить' : 'Закрепить'"
          >
            <svg viewBox="0 0 16 16" width="12" height="12" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9.5 1.5 14.5 6.5 13 8l-.5-.5-3 3V14l-1.5 1.5-2.5-4-4-2.5L3 7.5h3.5l3-3L9 4z"/></svg>
          </button>
          <div class="employee-avatar">
            {{ employee.name.charAt(0).toUpperCase() }}
          </div>
          <div class="employee-info">
            <div class="employee-name">{{ employee.name }}</div>
            <div class="employee-role">{{ employee.role }}</div>
          </div>
        </div>
        <div v-if="filteredColleagues.length === 0" class="empty-search">
          <p>Ничего не найдено</p>
        </div>
      </div>
    </aside>

    <section class="messages-main">
      <div v-if="!selectedEmployee" class="no-selection">
        <div class="no-selection-icon" aria-hidden="true">
          <svg viewBox="0 0 24 24" width="44" height="44" fill="none" stroke="currentColor" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round">
            <rect x="3" y="5" width="18" height="14" rx="2" />
            <path d="m3 7 9 6 9-6" />
          </svg>
        </div>
        <h3>Выберите сотрудника</h3>
        <p>Выберите сотрудника из списка слева, чтобы начать чат</p>
      </div>

      <div v-else class="chat-container">
        <div class="chat-header">
          <div class="chat-header-info">
            <div class="employee-avatar employee-avatar--small">
              {{ selectedEmployee.name.charAt(0).toUpperCase() }}
            </div>
            <div>
              <h3>{{ selectedEmployee.name }}</h3>
              <p>{{ selectedEmployee.role }} · {{ selectedEmployee.department }}</p>
            </div>
          </div>
        </div>

        <div ref="messagesPanelRef" class="messages-panel">
          <div v-if="isLoading" class="empty-messages">
            <p>Загрузка сообщений...</p>
          </div>
          <template v-else-if="messages.length === 0">
            <div class="empty-messages">
              <p>Нет сообщений. Начните общение!</p>
            </div>
          </template>
          <MessageBubble
            v-for="message in messages"
            :key="message.id"
            :message="message"
          />
        </div>

        <form class="message-input-form" @submit.prevent="sendMessage">
          <input
            v-model="messageText"
            type="text"
            placeholder="Введите сообщение..."
            :disabled="isSending"
          />
          <input ref="attachInputRef" type="file" multiple hidden @change="attachFiles" />
          <button
            type="button"
            class="attach-button"
            :disabled="isAttaching"
            title="Прикрепить файл — получатель увидит его в разделе «Полученные»"
            @click="attachInputRef?.click()"
          >
            <svg v-if="!isAttaching" viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48" />
            </svg>
            <span v-else class="attach-button__spinner" aria-hidden="true" />
          </button>
          <button
            type="submit"
            class="send-button"
            :disabled="!messageText.trim() || isSending"
          >
            Отправить
          </button>
        </form>
        <p v-if="attachError" class="attach-error">{{ attachError }}</p>
      </div>
    </section>
  </div>
</template>

<style scoped>
.messages-layout {
  display: grid;
  grid-template-columns: 300px minmax(0, 1fr);
  gap: 18px;
  height: 100%;
}

.employees-sidebar {
  border: 1px solid var(--line);
  border-radius: 10px;
  background: #ffffff;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  min-width: 0;
}

.employees-header {
  padding: 16px 16px 12px;
  border-bottom: 1px solid var(--line);
}

.search-box {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 12px;
  padding: 8px 12px;
  border: 1px solid var(--line);
  border-radius: 6px;
  background: #fff;
}

.search-icon {
  color: var(--muted);
  font-size: 14px;
  flex-shrink: 0;
}

.search-box input {
  flex: 1;
  border: 0;
  outline: 0;
  background: transparent;
  color: var(--text);
  font: inherit;
  font-size: 13px;
  padding: 0;
}

.search-box input::placeholder {
  color: var(--muted);
}

.pinned-section {
  padding: 8px 12px;
  border-bottom: 1px solid var(--line);
  background: rgba(46, 89, 74, 0.03);
}

.section-title {
  padding: 8px 4px 6px;
  font-family: var(--mono);
  font-size: 10px;
  font-weight: 500;
  color: var(--muted);
  text-transform: uppercase;
  letter-spacing: 0.06em;
}

.employees-list {
  flex: 1;
  overflow-y: auto;
  padding: 8px 12px;
}

.employees-list--no-pinned {
  padding-top: 12px;
}

.empty-search {
  padding: 20px;
  text-align: center;
  color: var(--muted);
  font-size: 13px;
}

.pin-button {
  display: grid;
  place-items: center;
  width: 24px;
  height: 24px;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: var(--muted);
  font-size: 12px;
  cursor: pointer;
  opacity: 0;
  transition: all 0.2s;
  flex-shrink: 0;
}

.employee-item:hover .pin-button {
  opacity: 1;
}

.pin-button:hover {
  background: rgba(46, 89, 74, 0.1);
}

.pin-button--pinned {
  opacity: 1;
  color: var(--amber);
  background: var(--amber-soft);
}

.employee-item--pinned {
  background: rgba(46, 89, 74, 0.04);
}

.employees-list {
  flex: 1;
  overflow-y: auto;
  padding: 8px 12px;
}

.employees-header h3 {
  margin: 0;
  font-size: 18px;
}

.employee-item {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  border: 1px solid transparent;
  border-radius: var(--radius-sm);
  background: transparent;
  cursor: pointer;
  transition: background 0.15s ease, border-color 0.15s ease;
  text-align: left;
  margin-bottom: 2px;
}

.employee-item:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 1px;
}

.employee-item:hover {
  background: var(--fill-soft);
}

.employee-item--active {
  background: var(--accent-soft);
  border-color: rgba(46, 89, 74, 0.32);
}

.employee-avatar {
  width: 40px;
  height: 40px;
  border-radius: var(--radius-sm);
  background: var(--fill);
  color: var(--accent);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  font-weight: 600;
  flex-shrink: 0;
}

.employee-avatar--small {
  width: 40px;
  height: 40px;
  font-size: 16px;
}

.employee-info {
  flex: 1;
  min-width: 0;
}

.employee-name {
  font-weight: 600;
  font-size: 14px;
  color: #172033;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.employee-role {
  font-size: 12px;
  color: var(--muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.messages-main {
  border: 1px solid var(--line);
  border-radius: 10px;
  background: #ffffff;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  min-height: 0;
  flex: 1;
}

.no-selection {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: 40px;
  color: var(--muted);
}

.no-selection-icon {
  margin-bottom: 16px;
  opacity: 0.45;
}

.no-selection h3 {
  margin: 0 0 8px;
  color: var(--text);
  font-size: 20px;
}

.no-selection p {
  margin: 0;
  font-size: 14px;
}

.chat-container {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.chat-header {
  padding: 20px;
  border-bottom: 1px solid var(--line);
}

.chat-header-info {
  display: flex;
  align-items: center;
  gap: 12px;
}

.chat-header-info h3 {
  margin: 0;
  font-size: 18px;
}

.chat-header-info p {
  margin: 4px 0 0;
  font-size: 13px;
  color: var(--muted);
}

.messages-panel {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.empty-messages {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--muted);
  font-size: 14px;
}

.message-input-form {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 44px auto;
  gap: 10px;
  padding: 16px 20px;
  border-top: 1px solid var(--line);
  background: #ffffff;
}

.attach-button {
  display: grid;
  place-items: center;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  color: var(--muted);
  background: var(--panel);
}

.attach-button:hover:not(:disabled) {
  color: var(--text);
  background: var(--fill-soft);
}

.attach-button__spinner {
  width: 14px;
  height: 14px;
  border: 2px solid var(--line);
  border-top-color: var(--accent);
  border-radius: 50%;
  animation: attach-spin 0.7s linear infinite;
}

@keyframes attach-spin {
  to { transform: rotate(360deg); }
}

.attach-error {
  margin: 8px 20px 14px;
  color: var(--danger);
  font-size: 12px;
}

.message-input-form input {
  min-height: 48px;
  padding: 0 16px;
  border: 1px solid var(--line);
  border-radius: 6px;
  background: #fff;
  color: var(--text);
  font: inherit;
}

.message-input-form input:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.send-button {
  border: 0;
  border-radius: 6px;
  min-height: 48px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}

.send-button {
  padding: 0 20px;
  color: #fff;
  background: var(--accent);
  box-shadow: 0 8px 24px rgba(31, 36, 39, 0.12);
}

.send-button:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 8px 24px rgba(31, 36, 39, 0.12);
}

.send-button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

@media (max-width: 1024px) {
  .messages-layout {
    grid-template-columns: 1fr;
    gap: 14px;
  }

  .employees-sidebar {
    max-height: 220px;
  }

  .search-box {
    margin-top: 8px;
  }

  .pinned-section {
    padding: 6px 10px;
  }

  .section-title {
    font-size: 10px;
    padding: 6px 4px 4px;
  }

  .messages-main {
    min-height: 400px;
  }
}

@media (max-width: 640px) {
  .employees-sidebar {
    border-radius: 8px;
    max-height: 180px;
  }

  .employees-header {
    padding: 12px 12px 8px;
  }

  .employees-header h3 {
    font-size: 16px;
  }

  .search-box {
    margin-top: 8px;
    padding: 6px 10px;
  }

  .search-icon {
    font-size: 12px;
  }

  .search-box input {
    font-size: 14px;
  }

  .pinned-section {
    padding: 4px 8px;
  }

  .section-title {
    padding: 4px 2px 2px;
  }

  .employees-list {
    padding: 6px 8px;
  }

  .employee-item {
    padding: 8px;
    gap: 8px;
  }

  .employee-avatar {
    width: 36px;
    height: 36px;
    font-size: 14px;
  }

  .employee-name {
    font-size: 13px;
  }

  .employee-role {
    font-size: 11px;
  }

  .pin-button {
    width: 20px;
    height: 20px;
    font-size: 10px;
  }

  .messages-main {
    border-radius: 8px;
    min-height: 350px;
  }

  .no-selection {
    padding: 24px;
  }

  .no-selection-icon {
    font-size: 48px;
  }

  .no-selection h3 {
    font-size: 16px;
  }

  .no-selection p {
    font-size: 13px;
  }

  .chat-header {
    padding: 14px;
  }

  .chat-header-info {
    gap: 10px;
  }

  .employee-avatar--small {
    width: 36px;
    height: 36px;
    font-size: 14px;
  }

  .chat-header-info h3 {
    font-size: 16px;
  }

  .chat-header-info p {
    font-size: 12px;
  }

  .messages-panel {
    padding: 12px;
    gap: 8px;
  }

  .message-input-form {
    padding: 10px 12px;
    grid-template-columns: minmax(0, 1fr) 40px auto;
    gap: 8px;
  }

  .attach-button {
    min-height: 42px;
  }

  .message-input-form input {
    min-height: 42px;
    padding: 0 12px;
    border-radius: 6px;
    font-size: 16px;
  }

  .send-button {
    min-height: 42px;
    border-radius: 6px;
    padding: 0 14px;
    font-size: 14px;
  }
}

@media (max-width: 380px) {
  .employees-sidebar {
    max-height: 160px;
  }

  .employees-header {
    padding: 10px 10px 6px;
  }

  .search-box {
    margin-top: 6px;
    padding: 5px 8px;
  }

  .search-box input {
    font-size: 13px;
  }

  .pinned-section {
    padding: 3px 6px;
  }

  .section-title {
    font-size: 9px;
  }

  .employees-list {
    padding: 4px 6px;
  }

  .employee-item {
    padding: 6px;
    gap: 6px;
  }

  .employee-avatar {
    width: 32px;
    height: 32px;
    font-size: 12px;
  }

  .employee-name {
    font-size: 12px;
  }

  .employee-role {
    font-size: 10px;
  }

  .pin-button {
    width: 18px;
    height: 18px;
    font-size: 9px;
  }

  .messages-main {
    min-height: 300px;
  }

  .messages-panel {
    padding: 8px;
  }

  .message-input-form {
    padding: 8px 10px;
  }

  .message-input-form input {
    min-height: 38px;
    font-size: 14px;
  }

  .send-button {
    padding: 0 10px;
    font-size: 13px;
  }
}
</style>