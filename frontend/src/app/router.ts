import { createRouter, createWebHistory } from 'vue-router'
import WorkspacePage from '@/pages/WorkspacePage.vue'
import FileViewerPage from '@/pages/FileViewerPage.vue'

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'workspace',
      component: WorkspacePage,
    },
    {
      path: '/viewer/:id',
      name: 'file-viewer',
      component: FileViewerPage,
    },
  ],
})
