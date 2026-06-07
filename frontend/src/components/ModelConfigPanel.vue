<template>
  <Transition name="fade">
    <div v-if="chat.state.showModelConfig" class="backdrop" @click="chat.toggleModelConfig()">
      <section class="modal" @click.stop>
        <header class="modal-head">
          <div>
            <p class="modal-eyebrow">模型配置</p>
            <h2>Model Config</h2>
          </div>
          <button class="close-btn" @click="chat.toggleModelConfig()" aria-label="关闭">
            <svg width="14" height="14" viewBox="0 0 14 14" fill="none">
              <path d="M3 3L11 11M11 3L3 11" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>
            </svg>
          </button>
        </header>

        <div class="form-grid">
          <label>
            <span>Provider</span>
            <input v-model="chat.state.modelConfig.providerName" placeholder="OpenAI-compatible" />
          </label>
          <label>
            <span>API Key</span>
            <input v-model="chat.state.modelConfig.apiKey" type="password" placeholder="sk-…" />
          </label>
          <label>
            <span>Base URL</span>
            <input v-model="chat.state.modelConfig.baseUrl" placeholder="https://api.example.com/v1" />
          </label>
          <label>
            <span>Model ID</span>
            <input v-model="chat.state.modelConfig.modelId" placeholder="gpt-4o-mini / local-model" />
          </label>
          <label>
            <span>Temperature</span>
            <input v-model="chat.state.modelConfig.temperature" type="number" step="0.1" min="0" max="2" />
          </label>
          <label>
            <span>Max Tokens</span>
            <input v-model="chat.state.modelConfig.maxTokens" type="number" min="128" />
          </label>
          <label>
            <span>Timeout (s)</span>
            <input v-model="chat.state.modelConfig.timeoutSeconds" type="number" min="5" />
          </label>
          <label class="check-row">
            <input v-model="chat.state.modelConfig.stream" type="checkbox" />
            <span>启用流式输出</span>
          </label>
          <label class="check-row">
            <input v-model="chat.state.modelConfig.enableThinking" type="checkbox" />
            <span>启用深度思考（DeepSeek reasoning_effort=high）</span>
          </label>
          <label class="check-row full">
            <input v-model="chat.state.modelConfig.persistLocal" type="checkbox" />
            <span>保存非敏感配置到本地（API Key 不会写入本地存储）</span>
          </label>
        </div>

        <p class="security-note">
          当前 Key：{{ chat.maskedApiKey }}。API Key 不会写入会话日志或浏览器 console。
        </p>

        <footer class="modal-footer">
          <button class="primary-btn" @click="chat.testCurrentModelConfig" :disabled="chat.state.modelConfig.testStatus === 'testing'">
            {{ chat.state.modelConfig.testStatus === 'testing' ? '测试中…' : '测试连接' }}
          </button>
          <span :class="['test-status', chat.state.modelConfig.testStatus]">{{ chat.state.modelConfig.testMessage }}</span>
        </footer>
      </section>
    </div>
  </Transition>
</template>

<script setup>
import { inject } from 'vue'

const chat = inject('chat')
</script>

<style scoped>
.backdrop {
  position: fixed;
  inset: 0;
  z-index: 60;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(17, 17, 17, 0.28);
  backdrop-filter: blur(4px);
}
.modal {
  width: min(620px, calc(100vw - 32px));
  max-height: calc(100vh - 64px);
  overflow: auto;
  border: 1px solid var(--line);
  border-radius: var(--radius-3);
  background: var(--surface-1);
  padding: var(--space-5);
  box-shadow: var(--shadow-3);
}
.modal-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  margin-bottom: var(--space-5);
}
.modal-eyebrow {
  font-size: 11px;
  font-weight: 600;
  color: var(--ink-4);
  letter-spacing: 0.08em;
  text-transform: uppercase;
}
.modal-head h2 {
  margin-top: 3px;
  font-size: 22px;
  font-weight: 600;
  letter-spacing: -0.02em;
}
.close-btn {
  width: 32px;
  height: 32px;
  border-radius: var(--radius-1);
  background: var(--surface-2);
  color: var(--ink-3);
  display: grid;
  place-items: center;
  transition: background 0.15s ease, color 0.15s ease;
}
.close-btn:hover {
  background: var(--surface-3);
  color: var(--ink-1);
}

.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}
label {
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 12px;
  color: var(--ink-2);
  font-weight: 500;
}
label input {
  height: 38px;
  border: 1px solid var(--line);
  border-radius: var(--radius-1);
  padding: 0 12px;
  background: var(--surface-2);
  color: var(--ink-1);
  font-size: 13px;
  transition: border-color 0.15s ease, background 0.15s ease;
}
label input:focus {
  background: var(--surface-1);
  border-color: var(--line-strong);
}
label input[type="number"] {
  font-variant-numeric: tabular-nums;
}
.check-row {
  flex-direction: row;
  align-items: center;
  gap: 8px;
}
.check-row input {
  width: 16px;
  height: 16px;
  accent-color: var(--ink-1);
}
.full {
  grid-column: 1 / -1;
}

.security-note {
  margin-top: 16px;
  padding: 12px;
  border-radius: var(--radius-1);
  background: var(--surface-0);
  color: var(--ink-3);
  font-size: 12px;
  line-height: 1.55;
}

.modal-footer {
  margin-top: 16px;
  display: flex;
  align-items: center;
  gap: 12px;
}
.primary-btn {
  padding: 10px 18px;
  border-radius: var(--radius-pill);
  background: var(--ink-1);
  color: #fff;
  font-size: 13px;
  font-weight: 600;
  transition: transform 0.2s var(--ease-out);
}
.primary-btn:hover:not(:disabled) {
  transform: translateY(-1px);
}
.primary-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}
.test-status {
  font-size: 12px;
  color: var(--ink-4);
}
.test-status.success {
  color: var(--success);
}
.test-status.failed {
  color: var(--danger);
}
</style>
