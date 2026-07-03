<script setup lang="ts">
import { ref, computed, onMounted, nextTick, watch } from 'vue'
import MessageBubble from '@/components/chat/MessageBubble.vue'
import type { Colleague, DirectMessage } from '@/shared/types'
import { backendApi } from '@/shared/api/backendApi'
import { useAuthStore } from '@/shared/stores/auth.store'

const authStore = useAuthStore()
const selectedEmployee = ref<Colleague | null>(null)
const messageText = ref('')
const messages = ref<DirectMessage[]>([])
const isSending = ref(false)
const colleagues = ref<Colleague[]>([])
const isLoading = ref(false)
const searchQuery = ref('')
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
    // Fallback to empty
  }
}

async function loadMessages(employeeId: string) {
  isLoading.value = true
  try {
    const chatMessages = await backendApi.getDirectMessages(employeeId, authStore.userId)
    messages.value = chatMessages.map((m) => ({
      id: m.id,
      employeeId,
      senderId: m.role === 'user' ? authStore.userId : employeeId,
      text: m.text,
      createdAt: m.createdAt,
    }))
    await nextTick()
    scrollToEnd()
  } catch {
    messages.value = []
  } finally {
    isLoading.value = false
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

function scrollToEnd() {
  const panel = document.querySelector('.messages-panel')
  if (panel) panel.scrollTop = panel.scrollHeight
}

function handleFileAttach() {
  const input = document.createElement('input')
  input.type = 'file'
  input.multiple = true
  input.onchange = (e) => {
    const files = (e.target as HTMLInputElement).files
    if (files && files.length > 0 && selectedEmployee.value) {
      Array.from(files).forEach(file => {
        const fileMessage: DirectMessage = {
          id: `msg-${Date.now()}-${file.name}`,
          employeeId: selectedEmployee.value!.id,
          senderId: authStore.userId,
          text: `📎 Файл: ${file.name}`,
          createdAt: new Date().toISOString(),
        }
        messages.value.push(fileMessage)
      })
    }
  }
  input.click()
}

onMounted(async () => {
  await loadColleagues()
})

watch(selectedEmployee, (newEmp) => {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
  if (newEmp) {
    pollTimer = setInterval(() => loadMessages(newEmp.id), 5000)
  }
})
</script>

<template>
  <div class="messages-layout">
    <aside class="employees-sidebar">
      <div class="employees-header">
        <h3>Сотрудники</h3>
        <div class="search-box">
          <span class="search-icon">⌕</span>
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
          <button
            v-for="employee in pinnedColleagues"
            :key="employee.id"
            class="employee-item employee-item--pinned"
            :class="{ 'employee-item--active': selectedEmployee?.id === employee.id }"
            @click="selectEmployee(employee)"
          >
            <button
              class="pin-button"
              :class="{ 'pin-button--pinned': isPinned(employee.id) }"
              @click.stop="togglePin(employee.id)"
              :title="isPinned(employee.id) ? 'Открепить' : 'Закрепить'"
            >
              📌
            </button>
            <div class="employee-avatar">
              {{ employee.name.charAt(0).toUpperCase() }}
            </div>
            <div class="employee-info">
              <div class="employee-name">{{ employee.name }}</div>
              <div class="employee-role">{{ employee.role }}</div>
            </div>
          </button>
        </div>
      </template>

      <!-- Остальные -->
      <div class="employees-list" :class="{ 'employees-list--no-pinned': !pinnedColleagues.length }">
        <div v-if="unpinnedColleagues.length" class="section-title">Остальные</div>
        <button
          v-for="employee in unpinnedColleagues"
          :key="employee.id"
          class="employee-item"
          :class="{ 'employee-item--active': selectedEmployee?.id === employee.id }"
          @click="selectEmployee(employee)"
        >
          <button
            class="pin-button"
            :class="{ 'pin-button--pinned': isPinned(employee.id) }"
            @click.stop="togglePin(employee.id)"
            :title="isPinned(employee.id) ? 'Открепить' : 'Закрепить'"
          >
            📌
          </button>
          <div class="employee-avatar">
            {{ employee.name.charAt(0).toUpperCase() }}
          </div>
          <div class="employee-info">
            <div class="employee-name">{{ employee.name }}</div>
            <div class="employee-role">{{ employee.role }}</div>
          </div>
        </button>
        <div v-if="filteredColleagues.length === 0" class="empty-search">
          <p>Ничего не найдено</p>
        </div>
      </div>
    </aside>

    <section class="messages-main">
      <div v-if="!selectedEmployee" class="no-selection">
        <div class="no-selection-icon">✉</div>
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

        <div class="messages-panel">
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
          <button
            type="button"
            class="attach-button"
            @click="handleFileAttach"
            title="Прикрепить файл"
          >
            ✚
          </button>
          <button 
            type="submit" 
            class="send-button"
            :disabled="!messageText.trim() || isSending"
          >
            Отправить
          </button>
        </form>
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
  border-radius: 24px;
  background: rgba(255, 255, 255, 0.76);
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
  border-radius: 12px;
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
  background: rgba(81, 119, 255, 0.03);
}

.section-title {
  padding: 8px 4px 6px;
  font-size: 11px;
  font-weight: 800;
  color: var(--muted);
  text-transform: uppercase;
  letter-spacing: 0.05em;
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
  background: rgba(81, 119, 255, 0.1);
}

.pin-button--pinned {
  opacity: 1;
  color: #294bd6;
  background: var(--accent-soft);
}

.employee-item--pinned {
  background: rgba(81, 119, 255, 0.04);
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
  padding: 12px;
  border: 1px solid transparent;
  border-radius: 16px;
  background: transparent;
  cursor: pointer;
  transition: all 0.2s;
  text-align: left;
  margin-bottom: 4px;
}

.employee-item:hover {
  background: #f6f7fb;
}

.employee-item--active {
  background: var(--accent-soft);
  border-color: rgba(81, 119, 255, 0.32);
}

.employee-avatar {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  background: linear-gradient(135deg, #4f46e5, #7c3aed);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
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
  border-radius: 20px;
  background: rgba(255, 255, 255, 0.76);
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
  font-size: 64px;
  margin-bottom: 16px;
  opacity: 0.5;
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
  grid-template-columns: minmax(0, 1fr) 48px auto;
  gap: 10px;
  padding: 16px 20px;
  border-top: 1px solid var(--line);
  background: rgba(255, 255, 255, 0.5);
}

.message-input-form input {
  min-height: 48px;
  padding: 0 16px;
  border: 1px solid var(--line);
  border-radius: 14px;
  background: #fff;
  color: var(--text);
  font: inherit;
}

.message-input-form input:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.attach-button,
.send-button {
  border: 0;
  border-radius: 14px;
  min-height: 48px;
  font-weight: 800;
  cursor: pointer;
  transition: all 0.2s;
}

.attach-button {
  width: 48px;
  background: #eef3f8;
  font-size: 20px;
}

.attach-button:hover {
  background: #e0e7f0;
}

.send-button {
  padding: 0 20px;
  color: #fff;
  background: linear-gradient(135deg, var(--accent), var(--accent-2));
  box-shadow: 0 12px 30px rgba(81, 119, 255, 0.28);
}

.send-button:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 14px 34px rgba(81, 119, 255, 0.35);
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
    border-radius: 16px;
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
    border-radius: 16px;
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

  .message-input-form input {
    min-height: 42px;
    padding: 0 12px;
    border-radius: 12px;
    font-size: 16px;
  }

  .attach-button,
  .send-button {
    min-height: 42px;
    border-radius: 12px;
  }

  .attach-button {
    width: 40px;
    font-size: 16px;
  }

  .send-button {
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