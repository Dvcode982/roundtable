<template>
  <aside class="status-panel">
    <!-- 头部状态 -->
    <section class="panel-block hero">
      <div class="hero-row">
        <div class="hero-status">
          <span class="status-dot" :class="chat.state.sessionStatus"></span>
          <span class="status-label">{{ statusLabel }}</span>
        </div>
        <button
          v-if="chat.state.sessionId"
          class="new-session-btn"
          @click="clearAndStartNew"
        >新会话</button>
      </div>
      <p class="hero-topic">{{ chat.state.topic || '尚未载入讨论主题' }}</p>
    </section>

    <!-- 指标 -->
    <section class="panel-block grid-3">
      <div class="metric">
        <span class="metric-num">{{ chat.state.serverCurrentRound }}</span>
        <span class="metric-hint">当前轮次</span>
      </div>
      <div class="metric">
        <span class="metric-num">{{ chat.state.messages.length }}</span>
        <span class="metric-hint">真实发言</span>
      </div>
      <div class="metric">
        <span class="metric-num">{{ chat.state.characters.length }}</span>
        <span class="metric-hint">Skill 角色</span>
      </div>
    </section>

    <!-- 错误 -->
    <section v-if="chat.state.apiError" class="panel-block error-block">
      <div class="block-head">
        <span>后端反馈</span>
        <button class="text-btn" @click="chat.clearError()">清除</button>
      </div>
      <p class="error-text">{{ chat.state.apiError }}</p>
    </section>

    <!-- 讨论完成 / 生成报告 -->
    <section v-if="isDiscussionComplete" class="panel-block complete-block">
      <p class="complete-text">五轮讨论已完成，是否需要生成报告？</p>
      <button class="primary-btn" @click="handleGenerateReport" :disabled="generating">
        {{ generating ? '生成中…' : '生成报告' }}
      </button>
    </section>

    <!-- 历史 -->
    <section class="panel-block list-block">
      <div class="block-head">
        <span>历史对话</span>
        <div class="block-head-right">
          <a v-if="chat.state.sessionId" :href="chat.conversationDownloadUrl(chat.state.sessionId)" target="_blank" class="text-link">下载 JSON</a>
          <span class="chip">{{ chat.state.conversations.length }}</span>
        </div>
      </div>
      <div class="list-scroll">
        <button
          v-for="item in chat.state.conversations.slice(0, 8)"
          :key="item.id"
          class="list-item"
          :class="{ active: chat.state.sessionId === item.id }"
          @click="chat.loadHistoricalConversation(item.id)"
        >
          <span class="list-item-title">{{ item.topic || item.id }}</span>
          <span class="list-item-meta">{{ item.speeches_count || 0 }} speeches · {{ item.rounds_completed || 0 }} rounds</span>
        </button>
      </div>
    </section>

    <!-- 报告 -->
    <section class="panel-block list-block flex-1">
      <div class="block-head">
        <span>真实报告</span>
        <span class="chip">{{ chat.state.reports.length }}</span>
      </div>

      <div v-if="chat.state.reportContent" class="report-preview">
        <div class="report-head">
          <span>{{ chat.state.activeReportId || '当前报告' }}</span>
          <a v-if="chat.state.activeReportId" :href="chat.reportDownloadUrl(chat.state.activeReportId)" target="_blank" class="text-link">下载 Markdown</a>
        </div>
        <pre>{{ chat.state.reportContent }}</pre>
      </div>
      <div v-else class="list-scroll">
        <button
          v-for="report in chat.state.reports.slice(0, 6)"
          :key="report.id"
          class="list-item"
          @click="chat.openReport(report.id)"
        >
          <span class="list-item-title">{{ report.title || report.id }}</span>
          <span class="list-item-meta">{{ report.size || 0 }} bytes</span>
        </button>
      </div>
    </section>
  </aside>

</template>

<script setup>
import { inject, computed, ref } from 'vue'

const chat = inject('chat')

const generating = ref(false)

const isDiscussionComplete = computed(() =>
  chat.state.sessionStatus === 'complete' && !chat.state.reportContent
)

async function handleGenerateReport() {
  generating.value = true
  try { await chat.endSession() } catch {}
  generating.value = false
}

function clearAndStartNew() {
  chat.state.sessionId = null
  chat.state.topic = ''
  chat.state.reportContent = ''
  chat.state.activeReportId = null
  chat.state.messages = []
  chat.state.speakingOrder = []
  chat.state.serverCurrentRound = 0
  chat.state.viewingRound = 1
  chat.state.totalRounds = 5
  chat.state.sessionStatus = 'idle'
  chat.state.apiError = null
}

const statusLabel = computed(() => {
  const map = {
    idle: '空闲 · 等待主题',
    loading: '连接后端中',
    setup: '会话已建立',
    running: '讨论进行中',
    complete: '讨论已完成',
    failed: '会话失败',
  }
  return map[chat.state.sessionStatus] || chat.state.sessionStatus
})
</script>

<style scoped>
.status-panel {
  width: 320px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  background: var(--surface-1);
  border: 1px solid var(--line);
  border-radius: var(--radius-3);
  box-shadow: var(--shadow-1);
  overflow-y: auto;
}

.panel-block {
  padding: 16px 18px;
  border-bottom: 1px solid var(--line);
}
.panel-block:last-child {
  border-bottom: 0;
}

/* Status */
.hero-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.hero-status {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 16px;
  font-weight: 600;
  letter-spacing: -0.01em;
  color: var(--ink-1);
}
.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 999px;
  background: var(--ink-4);
  flex-shrink: 0;
}
.status-dot.loading,
.status-dot.running {
  background: var(--accent);
}
.status-dot.converged,
.status-dot.complete {
  background: var(--ink-1);
}
.hero-topic {
  margin-top: 8px;
  font-size: 12px;
  color: var(--ink-3);
  line-height: 1.55;
}

.new-session-btn {
  padding: 4px 12px;
  border-radius: var(--radius-pill);
  background: var(--surface-2);
  color: var(--ink-2);
  font-size: 11px;
  font-weight: 500;
  white-space: nowrap;
  border: 1px solid var(--line);
  transition: background 0.15s ease, color 0.15s ease, border-color 0.15s ease;
}
.new-session-btn:hover {
  color: var(--ink-1);
  border-color: var(--line-strong);
  background: var(--surface-3);
}

/* Metrics */
.grid-3 {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
}
.metric {
  padding: 14px 8px;
  border: 1px solid var(--line);
  border-radius: var(--radius-2);
  background: var(--surface-0);
  text-align: center;
}
.metric-num {
  display: block;
  font-size: 22px;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--ink-1);
  font-variant-numeric: tabular-nums;
}
.metric-hint {
  display: block;
  margin-top: 2px;
  font-size: 10px;
  color: var(--ink-4);
}

/* Block head */
.block-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  font-size: 12px;
  font-weight: 600;
  color: var(--ink-3);
  letter-spacing: 0.04em;
  text-transform: uppercase;
  margin-bottom: 12px;
}
.block-head-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

.text-btn {
  font-size: 11px;
  color: var(--ink-3);
  padding: 2px 6px;
  border-radius: 4px;
  transition: color 0.15s ease, background 0.15s ease;
}
.text-btn:hover:not(:disabled) {
  color: var(--ink-1);
  background: var(--surface-2);
}
.text-btn:disabled {
  opacity: 0.3;
  cursor: not-allowed;
}

.text-link {
  font-size: 11px;
  color: var(--accent);
  text-decoration: none;
}
.text-link:hover {
  text-decoration: underline;
}

.chip {
  display: inline-block;
  padding: 2px 8px;
  border-radius: var(--radius-pill);
  font-size: 11px;
  font-weight: 500;
  color: var(--ink-2);
  border: 1px solid var(--line);
  background: var(--surface-0);
  font-variant-numeric: tabular-nums;
}

/* Error */
.error-block {
  background: var(--accent-soft);
}
.error-text {
  font-size: 12px;
  line-height: 1.6;
  color: var(--ink-1);
}

/* Discussion complete */
.complete-block {
  background: var(--surface-0);
  text-align: center;
}
.complete-text {
  font-size: 13px;
  color: var(--ink-2);
  margin-bottom: 12px;
  line-height: 1.55;
}
.complete-block .primary-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 10px 24px;
  border-radius: var(--radius-pill);
  background: var(--ink-1);
  color: #fff;
  font-size: 13px;
  font-weight: 600;
  transition: transform 0.2s var(--ease-out);
}
.complete-block .primary-btn:hover:not(:disabled) {
  transform: translateY(-1px);
}
.complete-block .primary-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

/* List */
.list-scroll {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.list-item {
  display: flex;
  flex-direction: column;
  gap: 3px;
  width: 100%;
  padding: 10px 12px;
  border: 1px solid var(--line);
  border-radius: var(--radius-1);
  background: var(--surface-0);
  text-align: left;
  transition: border-color 0.15s ease, background 0.15s ease;
}
.list-item:hover,
.list-item.active {
  border-color: var(--line-strong);
  background: var(--surface-2);
}
.list-item-title {
  font-size: 12px;
  color: var(--ink-1);
  line-height: 1.45;
}
.list-item-meta {
  font-size: 10px;
  color: var(--ink-4);
}

/* Report preview */
.report-preview {
  border: 1px solid var(--line);
  border-radius: var(--radius-1);
  background: var(--surface-0);
  padding: 12px;
  max-height: 360px;
  overflow: auto;
}
.report-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 8px;
  font-size: 11px;
  color: var(--ink-4);
}
.report-preview pre {
  white-space: pre-wrap;
  font-size: 12px;
  line-height: 1.55;
  color: var(--ink-2);
}

.flex-1 {
  flex: 1;
  min-height: 140px;
}

/* Responsive */
@media (max-width: 1200px) {
  .status-panel {
    width: 280px;
  }
}
@media (max-width: 768px) {
  .status-panel {
    display: none;
  }
}
</style>
