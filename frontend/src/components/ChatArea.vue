<template>
  <main class="chat">
    <!-- 轮次进度 -->
    <div class="round-rail">
      <div
        v-for="r in chat.roundProgress"
        :key="r.round"
        class="step"
        :class="`is-${r.status}`"
      >
        <span class="step-dot">{{ r.round }}</span>
        <span class="step-label">第 {{ r.round }} 轮</span>
      </div>
    </div>

    <!-- 对话流 -->
    <div class="thread" ref="messagesContainer">
      <div class="thread-list">
        <template v-for="(msg, idx) in chat.state.messages" :key="msg.id">
          <!-- 轮次分隔 -->
          <div
            v-if="idx === 0 || msg.round !== chat.state.messages[idx - 1].round"
            class="round-sep"
          >
            <span class="round-sep__label">第 {{ msg.round }} 轮</span>
          </div>

          <article
            class="msg"
            :class="{
              'is-dim': chat.state.selectedRoleId && chat.state.selectedRoleId !== msg.roleId,
              'is-selected': chat.state.selectedMessageId === msg.id
            }"
            @click="chat.highlightMessage(msg.id)"
          >
            <header class="msg-head">
              <span class="msg-avatar" :style="{ background: getRoleColor(msg.roleId) }">
                {{ initial(msg.roleId) }}
              </span>
              <span class="msg-author">{{ getRoleName(msg.roleId) }}</span>
              <span v-if="msg.type === 'research'" class="msg-tag">调研</span>
              <span v-if="msg.changedPosition" class="msg-tag msg-tag--soft">立场修正</span>
              <span class="msg-time">{{ msg.timestamp }}</span>
            </header>

            <div v-if="msg.type === 'research'" class="msg-research">
              <p class="msg-research__topic">{{ msg.researchTopic || '调研请求' }}</p>
              <p class="msg-body">{{ msg.content }}</p>
              <div class="research-progress">
                <div class="research-progress__track">
                  <div class="research-progress__fill" :style="{ width: `${msg.researchProgress || 0}%` }"></div>
                </div>
                <span>{{ msg.researchProgress || 0 }}%</span>
              </div>
            </div>
            <div v-else class="msg-text">
              <p class="msg-body">{{ msg.content }}</p>
              <div v-if="msg.mentalModels?.length" class="msg-chips">
                <span v-for="model in msg.mentalModels.slice(0, 4)" :key="model" class="msg-chip">{{ model }}</span>
              </div>
            </div>

            <footer class="msg-actions">
              <button class="msg-action" @click.stop="quoteMessage(msg)" aria-label="引用">
                <svg width="13" height="13" viewBox="0 0 14 14" fill="none">
                  <path d="M4 5H2C1.45 5 1 4.55 1 4V2C1 1.45 1.45 1 2 1H4C4.55 1 5 1.45 5 2V5L3 7M11 5H9C8.45 5 8 4.55 8 4V2C8 1.45 8.45 1 9 1H11C11.55 1 12 1.45 12 2V5L10 7" stroke="currentColor" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"/>
                </svg>
                引用
              </button>
              <button class="msg-action" @click.stop="copyMessage(msg)" aria-label="复制">
                <svg width="13" height="13" viewBox="0 0 14 14" fill="none">
                  <rect x="4" y="4" width="9" height="9" rx="1.5" stroke="currentColor" stroke-width="1.2"/>
                  <path d="M2 10H1.5C1.22 10 1 9.78 1 9.5V1.5C1 1.22 1.22 1 1.5 1H9.5C9.78 1 10 1.22 10 1.5V2" stroke="currentColor" stroke-width="1.2"/>
                </svg>
                {{ copiedId === msg.id ? '已复制' : '复制' }}
              </button>
            </footer>
          </article>
        </template>
      </div>

      <div v-if="chat.state.isStreaming || chat.state.streamBuffer" class="msg msg--stream">
        <header class="msg-head">
          <span class="msg-author">{{ chat.state.streamingSpeaker || '系统' }}</span>
          <span class="msg-stream-state">
            <span class="msg-stream-dot"></span>
            {{ chat.state.streamingStage || '正在接收流式内容' }}
          </span>
        </header>
        <p class="msg-body">{{ streamDisplay || '…' }}</p>
      </div>

      <div v-if="chat.state.messages.length === 0 && !chat.state.isStreaming" class="thread-empty">
        <div class="empty-mark"></div>
        <p v-if="chat.state.sessionStatus === 'complete'">讨论已完成，可在右侧生成报告</p>
        <p v-else>输入讨论主题，开始圆桌会议</p>
      </div>
    </div>

    <!-- 输入区 -->
    <footer class="composer">
      <div class="composer-box">
        <textarea
          v-model="inputText"
          rows="1"
          class="composer-input"
          :placeholder="composerPlaceholder"
          :disabled="chat.state.isStreaming"
          @keydown.enter.exact.prevent="handlePrimaryAction"
          ref="inputEl"
        ></textarea>
        <div class="composer-tools">
          <button
            v-if="!chat.state.sessionId || chat.state.sessionStatus === 'complete'"
            class="send-btn"
            @click="handlePrimaryAction"
            :disabled="isActionDisabled"
            aria-label="发送"
          >
            <svg width="14" height="14" viewBox="0 0 14 14" fill="none">
              <path d="M2 7L12 7M12 7L7.5 2.5M12 7L7.5 11.5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
          </button>
          <span v-else class="auto-indicator">
            <span class="auto-dot" :class="{ blink: chat.state.isStreaming }"></span>
            {{ chat.state.isStreaming ? '自动进行中' : '准备下一轮' }}
          </span>
        </div>
      </div>
    </footer>
  </main>
</template>

<script setup>
import { ref, inject, computed, nextTick, watch } from 'vue'

const chat = inject('chat')
const inputText = ref('')
const messagesContainer = ref(null)
const inputEl = ref(null)
const copiedId = ref(null)

const isActionDisabled = computed(() => {
  if (chat.state.sessionStatus === 'loading') return true
  if (chat.state.isStreaming) return true
  return !inputText.value.trim()
})

const composerPlaceholder = computed(() => {
  if (chat.state.isStreaming) return '讨论自动进行中…'
  if (chat.state.sessionStatus === 'complete') return '输入追问内容…'
  return '输入讨论主题，回车启动圆桌'
})

const streamDisplay = computed(() => {
  const buf = chat.state.streamBuffer || ''
  const key = '"content"'
  const start = buf.indexOf(key)
  if (start === -1) {
    return buf.trim().startsWith('{') ? '' : buf
  }
  // 跳过  "content": "  到 content 值的开头
  let pos = start + key.length
  while (pos < buf.length && (buf[pos] === ':' || buf[pos] === ' ' || buf[pos] === '\n')) pos++
  if (pos < buf.length && buf[pos] === '"') pos++
  let text = buf.slice(pos)
  // 截掉后面出现的 JSON 字段，如 ", "mental_models_used": 或 ", "changed_position":
  const end = text.search(/",?\s*"\w+"\s*:/)
  if (end !== -1) text = text.slice(0, end)
  // 清除末尾残余的 " 和 JSON 闭合符
  text = text.replace(/"\s*[\}\]]?\s*$/, '')
  return text.replace(/\\"/g, '"').replace(/\\n/g, '\n').replace(/\\\\/g, '\\')
})

function getRoleColor(roleId) {
  return chat.roleColorMap[roleId] || 'var(--ink-2)'
}

function getRoleName(roleId) {
  return chat.roleNameMap[roleId] || roleId || 'Unknown'
}

function initial(roleId) {
  return (getRoleName(roleId) || '').charAt(0)
}

async function handlePrimaryAction() {
  if (isActionDisabled.value) return
  try {
    if (chat.state.sessionStatus === 'complete') {
      await chat.appendQuestion(inputText.value.trim())
      inputText.value = ''
    } else {
      await chat.startNewSession(inputText.value.trim())
      inputText.value = ''
    }
    nextTick(() => scrollToBottom())
  } catch (e) {
    console.error(e)
  }
}

function copyMessage(msg) {
  const flash = () => {
    copiedId.value = msg.id
    setTimeout(() => { if (copiedId.value === msg.id) copiedId.value = null }, 1200)
  }
  navigator.clipboard.writeText(msg.content).then(flash).catch(() => {
    const textarea = document.createElement('textarea')
    textarea.value = msg.content
    textarea.style.position = 'fixed'
    textarea.style.opacity = '0'
    document.body.appendChild(textarea)
    textarea.select()
    document.execCommand('copy')
    document.body.removeChild(textarea)
    flash()
  })
}

function quoteMessage(msg) {
  const excerpt = msg.content.slice(0, 80).replace(/\s+/g, ' ').trim()
  inputText.value = `> ${excerpt}${msg.content.length > 80 ? '…' : ''}\n\n`
  nextTick(() => inputEl.value?.focus())
}

function scrollToBottom() {
  if (messagesContainer.value) {
    messagesContainer.value.scrollTo({ top: messagesContainer.value.scrollHeight, behavior: 'smooth' })
  }
}

watch(() => chat.state.messages.length, () => {
  nextTick(() => scrollToBottom())
})

watch(() => chat.state.streamBuffer, () => {
  nextTick(() => scrollToBottom())
})

watch(inputText, () => {
  const el = inputEl.value
  if (!el) return
  el.style.height = 'auto'
  el.style.height = `${Math.min(el.scrollHeight, 160)}px`
})
</script>

<style scoped>
.chat {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  background: var(--surface-0);
  border: 1px solid var(--line);
  border-radius: var(--radius-3);
  box-shadow: var(--shadow-1);
  overflow: hidden;
}

/* ---------- Round Rail ---------- */
.round-rail {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0;
  padding: 8px 28px;
  border-bottom: 1px solid var(--line);
}
.step {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  flex: 1;
  max-width: 80px;
  position: relative;
}
/* 连接线：step 之间从圆点中心到下一个圆点中心 */
.step:not(:last-child)::after {
  content: '';
  position: absolute;
  left: 50%;
  top: 11px;
  width: 100%;
  height: 1px;
  background: var(--line);
  transform: translateX(0);
}
.step.is-done:not(:last-child)::after,
.step.is-active:not(:last-child)::after {
  background: var(--ink-1);
}

.step-dot {
  width: 22px;
  height: 22px;
  border-radius: 999px;
  border: 1px solid var(--line-strong);
  background: var(--surface-1);
  font-size: 11px;
  font-weight: 600;
  color: var(--ink-3);
  display: grid;
  place-items: center;
  font-variant-numeric: tabular-nums;
  position: relative;
  z-index: 1;
  transition: background 0.25s ease, color 0.25s ease, border-color 0.25s ease;
}
.step-label {
  font-size: 11px;
  color: var(--ink-4);
  transition: color 0.25s ease;
  white-space: nowrap;
}

.step.is-active .step-dot {
  background: var(--ink-1);
  color: #fff;
  border-color: var(--ink-1);
}
.step.is-active .step-label {
  color: var(--ink-1);
  font-weight: 500;
}

.step.is-done .step-dot {
  background: var(--ink-1);
  color: #fff;
  border-color: var(--ink-1);
}
.step.is-done .step-label {
  color: var(--ink-3);
}

/* ---------- Round sep ---------- */
.round-sep {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 20px 0 10px;
}
.round-sep::after {
  content: '';
  flex: 1;
  height: 1px;
  background: var(--line);
}
.round-sep:first-child {
  padding-top: 0;
}
.round-sep:first-child::after {
  display: none;
}
.round-sep__label {
  font-size: 11px;
  font-weight: 600;
  color: var(--ink-4);
  letter-spacing: 0.06em;
  white-space: nowrap;
}

/* ---------- Thread ---------- */
.thread {
  flex: 1;
  overflow-y: auto;
  padding: 12px 28px 8px;
}
.thread-list {
  display: flex;
  flex-direction: column;
  gap: 0;
  max-width: 720px;
  margin: 0 auto;
}

/* ---------- Message ---------- */
.msg {
  padding: 14px 18px;
  border-radius: var(--radius-2);
  background: var(--surface-2);
  transition: background 0.18s ease, opacity 0.2s ease;
  cursor: pointer;
  position: relative;
}
.msg + .msg { margin-top: 4px; }
.msg:hover {
  background: var(--surface-3);
}
.msg.is-dim {
  opacity: 0.35;
}
.msg.is-selected {
  background: var(--surface-3);
  box-shadow: inset 2px 0 0 var(--ink-1);
}

.msg-head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}
.msg-avatar {
  width: 22px;
  height: 22px;
  border-radius: 999px;
  color: #fff;
  font-size: 11px;
  font-weight: 600;
  display: grid;
  place-items: center;
  letter-spacing: -0.02em;
}
.msg-author {
  font-size: 13px;
  font-weight: 600;
  color: var(--ink-1);
  letter-spacing: -0.005em;
}
.msg-time {
  margin-left: auto;
  font-size: 11px;
  color: var(--ink-4);
  font-variant-numeric: tabular-nums;
}
.msg-tag {
  font-size: 10px;
  font-weight: 600;
  padding: 2px 6px;
  border-radius: 4px;
  color: var(--accent);
  background: var(--accent-soft);
  letter-spacing: 0.02em;
}
.msg-tag--soft {
  color: var(--ink-2);
  background: var(--surface-2);
}

.msg-body {
  font-size: 14px;
  line-height: 1.7;
  color: var(--ink-1);
  white-space: pre-wrap;
  word-break: break-word;
}

/* ---- Mental model chips ---- */
.msg-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-top: 10px;
}
.msg-chip {
  padding: 2px 8px;
  border-radius: var(--radius-pill);
  background: var(--surface-2);
  color: var(--ink-3);
  font-size: 11px;
}

/* ---- Research body ---- */
.msg-research__topic {
  font-size: 12px;
  font-weight: 600;
  color: var(--accent);
  margin-bottom: 6px;
  letter-spacing: 0.01em;
}
.research-progress {
  margin-top: 10px;
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 11px;
  color: var(--ink-3);
}
.research-progress__track {
  flex: 1;
  height: 2px;
  background: var(--line);
  border-radius: 2px;
  overflow: hidden;
}
.research-progress__fill {
  height: 100%;
  background: var(--accent);
  transition: width 0.4s var(--ease-out);
}

/* ---- Message actions ---- */
.msg-actions {
  display: flex;
  gap: 4px;
  margin-top: 10px;
  opacity: 0;
  transition: opacity 0.15s ease;
}
.msg:hover .msg-actions,
.msg.is-selected .msg-actions {
  opacity: 1;
}
.msg-action {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 8px;
  border-radius: var(--radius-1);
  color: var(--ink-3);
  font-size: 11px;
  transition: background 0.15s ease, color 0.15s ease;
}
.msg-action:hover {
  background: var(--surface-3);
  color: var(--ink-1);
}

/* ---- Stream message ---- */
.msg--stream {
  border: 1px dashed var(--line-strong);
  background: var(--surface-0);
}
.msg--stream:hover {
  background: var(--surface-0);
}
.msg-stream-state {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-left: auto;
  font-size: 11px;
  color: var(--ink-3);
}
.msg-stream-dot {
  width: 6px;
  height: 6px;
  border-radius: 999px;
  background: var(--accent);
  animation: stream-pulse 1.4s ease-in-out infinite;
}
@keyframes stream-pulse {
  0%, 100% { opacity: 0.3; }
  50% { opacity: 1; }
}

/* ---- Empty ---- */
.thread-empty {
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 14px;
  color: var(--ink-4);
  font-size: 13px;
}
.empty-mark {
  width: 28px;
  height: 28px;
  border-radius: 999px;
  border: 1px dashed var(--line-strong);
}

/* ---------- Composer ---------- */
.composer {
  padding: 14px 16px;
  border-top: 1px solid var(--line);
}
.composer-box {
  display: flex;
  align-items: flex-end;
  gap: 8px;
  padding: 10px 12px;
  border: 1px solid var(--line-strong);
  border-radius: var(--radius-2);
  background: var(--surface-1);
  transition: border-color 0.15s ease, box-shadow 0.15s ease;
  max-width: 720px;
  margin: 0 auto;
}
.composer-box:focus-within {
  border-color: var(--ink-1);
  box-shadow: 0 0 0 4px rgba(17, 17, 17, 0.04);
}
.composer-input {
  flex: 1;
  background: transparent;
  border: none;
  resize: none;
  font-size: 14px;
  line-height: 1.55;
  color: var(--ink-1);
  min-height: 22px;
  max-height: 160px;
  padding: 2px 0;
}
.composer-input::placeholder {
  color: var(--ink-4);
}
.composer-tools {
  display: flex;
  align-items: center;
  gap: 6px;
}
.text-btn {
  padding: 6px 12px;
  font-size: 12px;
  color: var(--ink-2);
  border-radius: var(--radius-1);
  transition: background 0.15s ease, color 0.15s ease;
}
.text-btn:hover:not(:disabled) {
  color: var(--ink-1);
  background: var(--surface-2);
}
.text-btn:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}
.send-btn {
  width: 30px;
  height: 30px;
  display: grid;
  place-items: center;
  border-radius: 999px;
  background: var(--ink-1);
  color: #fff;
  transition: transform 0.2s var(--ease-out), background 0.15s ease;
}
.send-btn:hover:not(:disabled) {
  transform: translateX(2px);
}
.send-btn:disabled {
  background: var(--surface-3);
  color: var(--ink-4);
  cursor: not-allowed;
}

.auto-indicator {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--ink-3);
  white-space: nowrap;
}
.auto-dot {
  width: 6px;
  height: 6px;
  border-radius: 999px;
  background: var(--ink-3);
}
.auto-dot.blink {
  background: var(--accent);
  animation: auto-blink 1.6s ease-in-out infinite;
}
@keyframes auto-blink {
  0%, 100% { opacity: 0.2; }
  50% { opacity: 1; }
}

/* ---------- Transitions ---------- */
.msg-fade-enter-active {
  transition: opacity 0.32s var(--ease-out), transform 0.32s var(--ease-out);
}
.msg-fade-leave-active {
  transition: opacity 0.2s ease;
}
.msg-fade-enter-from {
  opacity: 0;
  transform: translateY(6px);
}
.msg-fade-leave-to {
  opacity: 0;
}

/* ---------- Responsive ---------- */
@media (max-width: 768px) {
  .round-rail { padding: 8px 12px; }
  .thread { padding: 8px 14px 4px; }
  .composer { padding: 10px 12px; }
}
</style>
