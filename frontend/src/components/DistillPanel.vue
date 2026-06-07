<template>
  <Transition name="fade">
    <div v-if="visible" class="backdrop" @click="$emit('close')">
      <section class="modal" @click.stop>
        <header class="modal-head">
          <div>
            <p class="modal-eyebrow">蒸馏新角色</p>
            <h2>蒸馏人物 Skill</h2>
          </div>
          <button class="close-btn" @click="$emit('close')" aria-label="关闭">
            <svg width="14" height="14" viewBox="0 0 14 14" fill="none">
              <path d="M3 3L11 11M11 3L3 11" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>
            </svg>
          </button>
        </header>

        <p class="hint">
          输入你想要蒸馏的人物名称。系统会用女娲蒸馏引擎
          自动生成完整的 SKILL.md 角色文件。
        </p>

        <label>
          <span>人物名称（中文）</span>
          <input v-model="name" placeholder="例如：张小龙" :disabled="busy" />
        </label>

        <label>
          <span>英文标识（选填，用于生成文件夹名）</span>
          <input v-model="englishName" placeholder="例如：zhang-xiaolong" :disabled="busy" />
        </label>

        <button class="primary-btn" @click="handleDistill" :disabled="busy || !name.trim()">
          {{ busy ? '蒸馏中…' : '开始蒸馏' }}
        </button>

        <div v-if="result" class="feedback" :class="{ ok: result.ok }">
          {{ result.message || result }}
        </div>
      </section>
    </div>
  </Transition>
</template>

<script setup>
import { ref, inject } from 'vue'
import * as api from '../data/index.js'

defineProps({ visible: { type: Boolean, default: false } })
defineEmits(['close'])

const chat = inject('chat')
const name = ref('')
const englishName = ref('')
const result = ref(null)
const busy = ref(false)

async function handleDistill() {
  busy.value = true
  result.value = null
  try {
    result.value = await api.distillCharacter({
      name: name.value.trim(),
      english_name: englishName.value.trim(),
      session_id: chat.state.sessionId,
      model_config: chat.getModelConfig(),
    })
    if (result.value.ok) {
      name.value = ''
      englishName.value = ''
    }
  } catch (e) {
    result.value = { ok: false, message: e.message }
  } finally {
    busy.value = false
  }
}
</script>

<style scoped>
.backdrop {
  position: fixed;
  inset: 0;
  z-index: 65;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(17, 17, 17, 0.28);
  backdrop-filter: blur(4px);
}
.modal {
  width: min(480px, calc(100vw - 32px));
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
  margin-bottom: 12px;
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

.hint {
  margin-bottom: 16px;
  font-size: 12px;
  color: var(--ink-3);
  line-height: 1.6;
}

label {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-bottom: 12px;
  font-size: 12px;
  color: var(--ink-2);
  font-weight: 500;
}
input {
  border: 1px solid var(--line);
  border-radius: var(--radius-1);
  padding: 10px 12px;
  background: var(--surface-2);
  color: var(--ink-1);
  font-size: 13px;
  transition: border-color 0.15s ease, background 0.15s ease;
}
input:focus {
  background: var(--surface-1);
  border-color: var(--line-strong);
}

.primary-btn {
  padding: 10px 24px;
  border-radius: var(--radius-pill);
  background: var(--ink-1);
  color: #fff;
  font-size: 13px;
  font-weight: 600;
  transition: transform 0.15s ease;
  margin-top: 4px;
}
.primary-btn:hover:not(:disabled) {
  transform: translateY(-1px);
}
.primary-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.note {
  margin-top: 10px;
  font-size: 11px;
  color: var(--ink-4);
}

.feedback {
  margin-top: 12px;
  padding: 10px 12px;
  border-radius: var(--radius-1);
  font-size: 12px;
  background: rgba(180, 35, 24, 0.08);
  color: var(--danger);
  line-height: 1.5;
}
.feedback.ok {
  background: rgba(4, 120, 87, 0.08);
  color: var(--success);
}
</style>
