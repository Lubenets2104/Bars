<script setup lang="ts">
import { useRouter } from 'vue-router'
import { useFilesStore } from '@/shared/stores/files.store'
import { detectFileType, isBusinessDocument } from '@/shared/utils/fileTypes'
import { accessLabel, formatDate, formatFileSize, statusLabel } from '@/shared/utils/format'

const router = useRouter()
const filesStore = useFilesStore()

function viewerHref(fileId: string) {
  return router.resolve({ name: 'file-viewer', params: { id: fileId } }).href
}

function handleFileClick(fileId: string) {
  if (filesStore.isSelectionMode) {
    filesStore.toggleFileSelection(fileId)
    return
  }
  filesStore.selectFile(fileId)
}
</script>

<template>
  <section
    class="file-list"
    :class="{
      'file-list--grid': filesStore.viewMode === 'grid',
      'file-list--selecting': filesStore.isSelectionMode,
    }"
  >
    <template v-if="filesStore.viewMode === 'list'">
      <div class="file-list__head">
        <span v-if="filesStore.isSelectionMode" class="selection-head">✓</span>
        <span>Документ</span>
        <span>Автор</span>
        <span>Формат</span>
        <span>Доступ</span>
        <span>Размер</span>
        <span>Дата</span>
      </div>

      <a
        v-for="file in filesStore.filteredFiles"
        :key="file.id"
        class="file-row"
        :class="{ 'file-row--selected': filesStore.selectedFileIds.includes(file.id) }"
        :href="viewerHref(file.id)"
        :title="filesStore.isSelectionMode ? `${file.name}. Нажмите, чтобы выбрать файл.` : `${file.name}. Средний клик откроет файл в новой вкладке.`"
        @click.prevent="handleFileClick(file.id)"
      >
        <span v-if="filesStore.isSelectionMode" class="selection-cell" @click.stop>
          <input
            type="checkbox"
            :checked="filesStore.selectedFileIds.includes(file.id)"
            :aria-label="`Выбрать файл ${file.name}`"
            @change="filesStore.toggleFileSelection(file.id)"
          />
        </span>
        <span class="file-name-cell">
          <span class="file-icon" :class="`file-icon--${file.kind}`">
            {{ detectFileType(file.name, file.mimeType).icon }}
          </span>
          <span>
            <strong>{{ file.name }}</strong>
            <small>{{ file.description }}</small>
          </span>
        </span>
        <span class="file-author-cell">
          <strong>{{ file.owner }}</strong>
          <small>загрузил файл</small>
        </span>
        <span>
          {{ detectFileType(file.name, file.mimeType).label }}
          <small v-if="!isBusinessDocument(file.kind)" class="warning-text">не для RAG</small>
        </span>
        <span>
          <mark class="access-chip" :class="`access-chip--${file.access}`">
            {{ accessLabel(file.access) }}
          </mark>
        </span>
        <span>{{ formatFileSize(file.size) }}</span>
        <span>{{ formatDate(file.uploadedAt) }}</span>
      </a>
    </template>

    <template v-else>
      <a
        v-for="file in filesStore.filteredFiles"
        :key="file.id"
        class="file-card"
        :class="{ 'file-card--selected': filesStore.selectedFileIds.includes(file.id) }"
        :href="viewerHref(file.id)"
        :title="filesStore.isSelectionMode ? `${file.name}. Нажмите, чтобы выбрать файл.` : `${file.name}. Средний клик откроет файл в новой вкладке.`"
        @click.prevent="handleFileClick(file.id)"
      >
        <span class="file-card__top">
          <span class="file-icon" :class="`file-icon--${file.kind}`">
            {{ detectFileType(file.name, file.mimeType).icon }}
          </span>
          <mark class="access-chip" :class="`access-chip--${file.access}`">
            {{ accessLabel(file.access) }}
          </mark>
        </span>
        <strong>{{ file.name }}</strong>
        <small>{{ file.description }}</small>
        <span class="file-card__meta file-card__author">
          <span>Автор</span>
          <strong>{{ file.owner }}</strong>
        </span>
        <span class="file-card__meta">
          <span>{{ formatFileSize(file.size) }}</span>
          <span>{{ formatDate(file.uploadedAt) }}</span>
        </span>
        <span class="file-card__bottom">
          <mark class="status-pill" :class="`status-pill--${file.status}`">
            {{ statusLabel(file.status) }}
          </mark>
          <span>{{ detectFileType(file.name, file.mimeType).label }}</span>
        </span>
        <label v-if="filesStore.isSelectionMode" class="file-card__checkbox" @click.stop>
          <input
            type="checkbox"
            :checked="filesStore.selectedFileIds.includes(file.id)"
            :aria-label="`Выбрать файл ${file.name}`"
            @change="filesStore.toggleFileSelection(file.id)"
          />
          <span>Выбрать</span>
        </label>
      </a>
    </template>

    <div v-if="!filesStore.filteredFiles.length" class="empty-state">
      <h3>Файлы не найдены</h3>
      <p>Попробуйте сменить папку, очистить поиск или загрузить новый документ.</p>
    </div>
  </section>
</template>

<style scoped>
.file-list {
  display: grid;
  width: 100%;
  min-height: 520px;
  align-content: start;
  gap: 8px;
  flex: 1;
}

.file-list__head,
.file-row {
  display: grid;
  grid-template-columns: minmax(220px, 1.5fr) 130px 100px 110px 70px 105px;
  gap: 12px;
  align-items: center;
}

.file-list--selecting .file-list__head,
.file-list--selecting .file-row {
  grid-template-columns: 34px minmax(200px, 1.5fr) 120px 95px 105px 70px 105px;
}

.file-list__head {
  padding: 0 14px 6px;
  color: var(--muted);
  font-family: var(--mono);
  font-size: 10px;
  font-weight: 500;
  letter-spacing: 0.05em;
  text-transform: uppercase;
}

.file-row {
  width: 100%;
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 13px 14px;
  background: #fff;
  text-align: left;
  transition: transform 0.16s ease, box-shadow 0.16s ease;
  text-decoration: none;
  color: inherit;
}

.file-row:hover {
  transform: translateY(-1px);
  box-shadow: 0 8px 24px rgba(31, 36, 39, 0.12);
}

.file-name-cell {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

.file-name-cell > span:last-child {
  min-width: 0;
}

.file-name-cell strong,
.file-name-cell small {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.file-icon {
  display: grid;
  place-items: center;
  width: 40px;
  height: 40px;
  flex: 0 0 auto;
  border-radius: var(--radius-sm);
  color: var(--accent);
  background: var(--accent-soft);
  font-family: var(--mono);
  font-size: 10px;
  font-weight: 500;
}

.file-icon--word { color: #315fbd; background: #e9f0ff; }
.file-icon--excel { color: #2f7d5b; background: #e8f5ef; }
.file-icon--powerpoint { color: #b3633e; background: #fff0e9; }
.file-icon--pdf { color: #b33f48; background: #fff0f1; }
.file-icon--text { color: #5f6978; background: var(--fill); }
.file-icon--unknown { color: #7d6b2c; background: #fff7d7; }

.file-author-cell strong,
.file-author-cell small {
  display: block;
}

.file-author-cell strong {
  overflow: hidden;
  color: var(--text);
  font-size: 13px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.file-author-cell small {
  margin-top: 3px;
  color: var(--muted);
  font-size: 11px;
}

.access-chip {
  display: inline-flex;
  align-items: center;
  width: fit-content;
  border: 0;
  border-radius: 4px;
  padding: 4px 7px;
  font-family: var(--mono);
  font-size: 10.5px;
  font-weight: 500;
}

.access-chip--private { color: var(--warning); background: var(--amber-soft); }
.access-chip--shared { color: var(--accent); background: var(--accent-soft); }
.access-chip--company { color: var(--success); background: #e6efe9; }

.status-pill {
  display: inline-flex;
  align-items: center;
  border-radius: 4px;
  padding: 4px 7px;
  font-family: var(--mono);
  font-size: 10.5px;
  font-weight: 500;
}

.status-pill--ready { color: var(--success); background: #e6efe9; }
.status-pill--processing { color: var(--accent); background: var(--accent-soft); }
.status-pill--uploaded { color: #5f6978; background: var(--fill); }
.status-pill--error { color: var(--danger); background: #fff0f1; }

.warning-text {
  display: block;
  color: var(--warning);
  font-size: 11px;
}

.selection-head,
.selection-cell {
  display: grid;
  place-items: center;
}

.selection-cell input {
  width: 18px;
  height: 18px;
  accent-color: var(--accent);
}

.file-row--selected {
  border-color: rgba(46, 89, 74, .46) !important;
  background: var(--accent-soft) !important;
  box-shadow: 0 8px 24px rgba(31, 36, 39, 0.12);
}

.file-list--grid {
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  grid-auto-rows: minmax(230px, auto);
  align-items: stretch;
}

.file-card {
  width: 100%;
  min-height: 230px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 16px;
  background: #fff;
  text-align: left;
  transition: transform 0.16s ease, box-shadow 0.16s ease;
  text-decoration: none;
  color: inherit;
}

.file-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 24px rgba(31, 36, 39, 0.12);
}

.file-card > strong {
  line-height: 1.35;
  overflow-wrap: anywhere;
}

.file-card > small {
  color: var(--muted);
  line-height: 1.45;
}

.file-card__top,
.file-card__meta,
.file-card__bottom {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.file-card__meta,
.file-card__bottom span {
  color: var(--muted);
  font-size: 12px;
}

.file-card__bottom {
  margin-top: auto;
}

.file-card__author strong,
.file-card__author span {
  display: block;
}

.file-card__checkbox {
  align-self: center;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  margin-top: 4px;
  border: 1px solid var(--line);
  border-radius: 999px;
  padding: 8px 12px;
  color: var(--accent);
  background: var(--accent-soft);
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
}

.file-card--selected {
  border-color: rgba(46, 89, 74, .46) !important;
  background: var(--accent-soft) !important;
  box-shadow: 0 8px 24px rgba(31, 36, 39, 0.12);
}

.empty-state {
  padding: 50px;
  border: 1px dashed var(--line);
  border-radius: 10px;
  text-align: center;
}

@media (max-width: 1024px) {
  .file-list__head,
  .file-row {
    grid-template-columns: minmax(200px, 1.4fr) 1fr 100px 90px;
  }

  .file-list__head > *:nth-child(3),
  .file-list__head > *:nth-child(5),
  .file-row > *:nth-child(3),
  .file-row > *:nth-child(5) {
    display: none;
  }
}

@media (max-width: 640px) {
  .file-list {
    min-height: auto;
  }

  .file-list__head,
  .file-row {
    grid-template-columns: 1fr 80px;
    gap: 8px;
    padding: 10px;
  }

  .file-list__head > *:nth-child(2),
  .file-list__head > *:nth-child(3),
  .file-list__head > *:nth-child(4),
  .file-list__head > *:nth-child(5),
  .file-row > *:nth-child(2),
  .file-row > *:nth-child(3),
  .file-row > *:nth-child(4),
  .file-row > *:nth-child(5) {
    display: none;
  }

  .file-name-cell {
    gap: 8px;
  }

  .file-icon {
    width: 36px;
    height: 36px;
    font-size: 10px;
  }

  .file-name-cell strong {
    font-size: 13px;
  }

  .file-name-cell small {
    font-size: 11px;
  }

  .empty-state {
    padding: 30px;
    border-radius: 8px;
  }

  .empty-state h3 {
    font-size: 16px;
  }

  .empty-state p {
    font-size: 13px;
  }

  .file-list--grid {
    grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  }

  .file-card {
    border-radius: 8px;
    padding: 12px;
  }

  .file-card__checkbox {
    padding: 6px 10px;
    font-size: 11px;
  }
}

@media (max-width: 380px) {
  .file-list__head,
  .file-row {
    padding: 8px;
  }

  .file-name-cell {
    gap: 6px;
  }

  .file-icon {
    width: 32px;
    height: 32px;
  }

  .file-name-cell strong {
    font-size: 12px;
  }

  .file-name-cell small {
    font-size: 10px;
  }
}
</style>
