<template>
  <header class="topbar">
    <div class="topbar-side topbar-left">
      <button class="icon-btn icon-btn--menu" @click="chat.toggleLeftDrawer()" aria-label="角色列表">
        <svg width="18" height="12" viewBox="0 0 18 12" fill="none">
          <path d="M0 1H18M0 6H18M0 11H18" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>
        </svg>
      </button>
      <div class="brand">
        <span class="brand-mark" aria-hidden="true"></span>
        <span class="brand-name">Roundtable</span>
      </div>
    </div>

    <div class="topbar-center">
      <p class="topic" :class="{ 'is-empty': !chat.state.topic }">
        {{ chat.state.topic || '选择一场历史讨论，或启动新的圆桌' }}
      </p>
    </div>

    <div class="topbar-side topbar-right">
      <button
        class="pill-btn"
        :class="{ 'pill-btn--ok': chat.modelConfigured }"
        @click="chat.toggleModelConfig()"
      >
        <span class="pill-dot"></span>
        {{ chat.modelConfigured ? '模型已就绪' : '配置模型' }}
      </button>
      <button class="icon-btn" @click="chat.toggleFullscreen()" :aria-label="chat.state.isFullscreen ? '退出全屏' : '全屏'">
        <svg width="14" height="14" viewBox="0 0 14 14" fill="none">
          <path d="M1 5V1H5M9 1H13V5M13 9V13H9M5 13H1V9" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>
        </svg>
      </button>
    </div>
  </header>
</template>

<script setup>
import { inject } from 'vue'

const chat = inject('chat')
</script>

<style scoped>
.topbar {
  height: var(--topbar-h);
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  align-items: center;
  padding: 0 var(--space-5);
  flex-shrink: 0;
  background: var(--surface-0);
  position: relative;
  z-index: 10;
}
.topbar::after {
  content: '';
  position: absolute;
  left: var(--space-5);
  right: var(--space-5);
  bottom: 0;
  height: 1px;
  background: var(--line);
}

.topbar-side {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}
.topbar-right {
  justify-content: flex-end;
}

/* ---- Brand ---- */
.brand {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  padding: 0 var(--space-1);
}
.brand-mark {
  width: 10px;
  height: 10px;
  border-radius: 2px;
  background: var(--ink-1);
  transform: rotate(45deg);
}
.brand-name {
  font-size: 14px;
  font-weight: 600;
  letter-spacing: -0.01em;
  color: var(--ink-1);
}

/* ---- Center topic ---- */
.topbar-center {
  display: flex;
  justify-content: center;
  min-width: 0;
  padding: 0 var(--space-4);
}
.topic {
  font-size: 13px;
  color: var(--ink-2);
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 560px;
}
.topic.is-empty {
  color: var(--ink-4);
  font-weight: 400;
}

/* ---- Icon button ---- */
.icon-btn {
  width: 32px;
  height: 32px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: var(--ink-2);
  border-radius: var(--radius-1);
  transition: background 0.15s ease, color 0.15s ease;
}
.icon-btn:hover {
  color: var(--ink-1);
  background: var(--surface-2);
}
.icon-btn--menu {
  display: none;
}

/* ---- Pill button ---- */
.pill-btn {
  height: 30px;
  padding: 0 12px;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  border-radius: var(--radius-pill);
  background: var(--surface-1);
  border: 1px solid var(--line);
  color: var(--ink-2);
  font-size: 12px;
  font-weight: 500;
  letter-spacing: -0.005em;
  transition: background 0.15s ease, border-color 0.15s ease, color 0.15s ease;
}
.pill-btn:hover {
  border-color: var(--line-strong);
  color: var(--ink-1);
}
.pill-dot {
  width: 6px;
  height: 6px;
  border-radius: 999px;
  background: var(--ink-4);
}
.pill-btn--ok {
  color: var(--ink-1);
  border-color: var(--ink-1);
  background: var(--surface-1);
}
.pill-btn--ok .pill-dot {
  background: var(--success);
}

/* ---- 响应式 ---- */
@media (max-width: 1180px) {
  .topic {
    max-width: 360px;
    font-size: 12px;
  }
}
@media (max-width: 768px) {
  .topbar {
    padding: 0 var(--space-3);
    grid-template-columns: auto 1fr auto;
  }
  .topbar::after {
    left: var(--space-3);
    right: var(--space-3);
  }
  .icon-btn--menu {
    display: inline-flex;
  }
  .brand-name {
    display: none;
  }
  .topbar-center {
    padding: 0 var(--space-2);
  }
  .topic {
    font-size: 12px;
    max-width: 100%;
    text-align: left;
  }
  .pill-btn {
    padding: 0 10px;
    font-size: 11px;
  }
}
</style>
