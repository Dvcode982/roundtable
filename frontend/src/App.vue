<template>
  <div class="app-shell">
    <!-- 加载状态 -->
    <div v-if="!chat.state.charactersLoaded" class="boot-screen">
      <div class="boot-mark">
        <span class="boot-dot"></span>
      </div>
      <p class="boot-text">正在连接后端服务</p>
      <p v-if="chat.state.charactersError" class="boot-error">{{ chat.state.charactersError }}</p>
    </div>

    <!-- 加载完成 -->
    <template v-else>
      <TopNavbar />
      <ModelConfigPanel />
      <DistillPanel :visible="chat.state.showDistillPanel" @close="chat.toggleDistillPanel()" />
      <div class="workbench">
        <RoleList />
        <ChatArea />
        <StatusPanel />
      </div>
    </template>
  </div>
</template>

<script setup>
import { provide, reactive, onMounted } from 'vue'
import { useChat } from './composables/useChat.js'
import TopNavbar from './components/TopNavbar.vue'
import RoleList from './components/RoleList.vue'
import ChatArea from './components/ChatArea.vue'
import StatusPanel from './components/StatusPanel.vue'
import ModelConfigPanel from './components/ModelConfigPanel.vue'
import DistillPanel from './components/DistillPanel.vue'

const chat = reactive(useChat())
provide('chat', chat)

onMounted(() => {
  chat.initData()
})
</script>

<style>
/* ============================================================
   Roundtable · Design System
   设计取向：克制、留白、单一字体、统一节奏
   ============================================================ */

*,
*::before,
*::after {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

:root {
  /* 表面 */
  --surface-0: #FAFAF7;
  --surface-1: #FFFFFF;
  --surface-2: #F4F3EE;
  --surface-3: #ECEAE2;

  /* 墨色 */
  --ink-1: #111111;
  --ink-2: #3C3C3A;
  --ink-3: #6E6E68;
  --ink-4: #A4A39B;

  /* 线条 */
  --line: rgba(17, 17, 17, 0.08);
  --line-strong: rgba(17, 17, 17, 0.14);

  /* 强调色 — 唯一一处的蓝，且只用于可点击/状态 */
  --accent: #2563EB;
  --accent-soft: rgba(37, 99, 235, 0.08);
  --accent-line: rgba(37, 99, 235, 0.24);

  /* 语义色 */
  --success: #047857;
  --danger: #B42318;

  /* 间距（8 的倍数） */
  --space-1: 4px;
  --space-2: 8px;
  --space-3: 12px;
  --space-4: 16px;
  --space-5: 24px;
  --space-6: 32px;
  --space-7: 48px;

  /* 圆角 */
  --radius-1: 8px;
  --radius-2: 12px;
  --radius-3: 16px;
  --radius-pill: 999px;

  /* 阴影 — 极轻、用来代替分割线 */
  --shadow-1: 0 1px 2px rgba(17, 17, 17, 0.04);
  --shadow-2: 0 6px 24px -8px rgba(17, 17, 17, 0.08), 0 1px 2px rgba(17, 17, 17, 0.04);
  --shadow-3: 0 24px 60px -16px rgba(17, 17, 17, 0.18);

  /* 字体 — 一套就够 */
  --font-sans: 'Inter', 'Noto Sans SC', -apple-system, BlinkMacSystemFont,
               'Segoe UI', system-ui, sans-serif;

  /* 缓动 */
  --ease-out: cubic-bezier(0.16, 1, 0.3, 1);

  /* 高度 */
  --topbar-h: 60px;
}

html,
body {
  height: 100%;
  overflow: hidden;
}

body {
  background: var(--surface-0);
  color: var(--ink-1);
  font-family: var(--font-sans);
  font-size: 14px;
  line-height: 1.6;
  letter-spacing: -0.005em;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  font-feature-settings: 'ss01', 'cv11';
}

#app {
  height: 100%;
}

/* ---- 滚动条：几乎无感 ---- */
::-webkit-scrollbar {
  width: 6px;
  height: 6px;
}
::-webkit-scrollbar-track {
  background: transparent;
}
::-webkit-scrollbar-thumb {
  background: transparent;
  border-radius: 999px;
}
*:hover > ::-webkit-scrollbar-thumb,
:hover::-webkit-scrollbar-thumb {
  background: rgba(17, 17, 17, 0.12);
}
::-webkit-scrollbar-thumb:hover {
  background: rgba(17, 17, 17, 0.22);
}

/* ---- 选区 ---- */
::selection {
  background: rgba(37, 99, 235, 0.16);
  color: var(--ink-1);
}

/* ---- 表单复位 ---- */
button,
input,
textarea,
select {
  font: inherit;
  color: inherit;
}
button {
  cursor: pointer;
  border: none;
  background: none;
  outline: none;
}
input,
textarea,
select {
  outline: none;
}
a {
  color: var(--accent);
  text-decoration: none;
}

/* ---- 焦点环 ---- */
:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
  border-radius: 4px;
}

/* ============================================================
   App Shell
   ============================================================ */
.app-shell {
  height: 100%;
  display: flex;
  flex-direction: column;
  position: relative;
  background: var(--surface-0);
}

.workbench {
  flex: 1;
  display: flex;
  min-height: 0;
  padding: var(--space-3);
  gap: var(--space-3);
}

/* ============================================================
   Boot Screen
   ============================================================ */
.boot-screen {
  position: fixed;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: var(--space-4);
  background: var(--surface-0);
  z-index: 100;
}
.boot-mark {
  width: 28px;
  height: 28px;
  border-radius: 999px;
  border: 1px solid var(--line-strong);
  display: grid;
  place-items: center;
}
.boot-dot {
  width: 6px;
  height: 6px;
  border-radius: 999px;
  background: var(--ink-1);
  animation: boot-pulse 1.4s ease-in-out infinite;
}
@keyframes boot-pulse {
  0%, 100% { opacity: 0.25; transform: scale(0.8); }
  50% { opacity: 1; transform: scale(1); }
}
.boot-text {
  font-size: 13px;
  color: var(--ink-3);
  letter-spacing: 0.01em;
}
.boot-error {
  color: var(--danger);
  font-size: 12px;
  max-width: 360px;
  text-align: center;
  line-height: 1.55;
}

/* ============================================================
   通用过渡
   ============================================================ */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.24s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

.slide-left-enter-active {
  transition: all 0.35s var(--ease-out);
}
.slide-left-leave-active {
  transition: all 0.2s ease;
}
.slide-left-enter-from {
  opacity: 0;
  transform: translateX(-12px);
}
.slide-left-leave-to {
  opacity: 0;
}

/* ---- prefers-reduced-motion: 尊重系统设置 ---- */
@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    animation-duration: 0.001ms !important;
    transition-duration: 0.001ms !important;
  }
}

/* ---- 响应式断点 ---- */
@media (max-width: 1180px) {
  .workbench {
    padding: var(--space-2);
    gap: var(--space-2);
  }
}
@media (max-width: 768px) {
  .workbench {
    padding: var(--space-2);
    gap: 0;
  }
}
</style>
