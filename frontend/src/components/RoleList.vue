<template>
  <aside class="role-panel" :class="{ 'is-open': chat.state.showLeftDrawer }">
    <header class="panel-head">
      <div class="head-row">
        <h3 class="panel-label">角色</h3>
        <span class="panel-count">{{ chat.state.selectedCharacterIds.length }}<span class="count-divider">/</span>{{ chat.state.characters.length }}</span>
      </div>
      <p v-if="chat.state.selectedCharacterIds.length >= 2" class="speak-order">
        发言顺序：{{ selectedOrderNames }}
      </p>
      <button class="ghost-btn" @click="chat.toggleDistillPanel()">
        <svg width="12" height="12" viewBox="0 0 12 12" fill="none">
          <path d="M6 2V10M2 6H10" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>
        </svg>
        蒸馏新角色
      </button>
    </header>

    <div class="panel-search">
      <svg class="search-icon" width="13" height="13" viewBox="0 0 14 14" fill="none">
        <circle cx="6" cy="6" r="4.5" stroke="currentColor" stroke-width="1.3"/>
        <path d="M10 10L13 13" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/>
      </svg>
      <input v-model="chat.state.roleSearchText" placeholder="搜索角色或领域" />
      <select v-model="chat.state.roleDomainFilter" class="domain-select">
        <option v-for="domain in chat.availableDomains" :key="domain" :value="domain">{{ domain }}</option>
      </select>
    </div>

    <div class="role-scroll">
      <button
        v-for="role in chat.filteredRoles"
        :key="role.id"
        class="role-card"
        :class="{
          'is-active': chat.state.selectedRoleId === role.id,
          'is-speaking': chat.state.speakingRoleId === role.id,
          'is-chosen': isChosen(role)
        }"
        @click="chat.selectRole(role.id)"
      >
        <span class="role-avatar" :style="{ background: avatarBg(role), color: avatarFg(role) }">
          {{ initial(role) }}
        </span>
        <span class="role-meta">
          <span class="role-name">{{ role.nameCN || role.name }}</span>
          <span class="role-field">{{ role.field }}</span>
        </span>
        <span
          class="role-index"
          :class="{ 'is-on': isChosen(role) }"
          @click.stop="chat.toggleCharacterSelection(role.id)"
        >
          <template v-if="isChosen(role)">{{ chosenIndex(role) }}</template>
          <svg v-else width="10" height="10" viewBox="0 0 10 10" fill="none">
            <path d="M10 6V9C10 9.55 9.55 10 9 10H1C0.45 10 0 9.55 0 9V6H10Z" fill="currentColor" opacity="0.15"/>
            <path d="M1 5H9M5 1V9" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/>
          </svg>
        </span>
      </button>
    </div>

    <Transition name="slide-up">
      <div v-if="chat.selectedRole" class="role-detail">
        <div class="detail-head">
          <span class="detail-label">档案</span>
          <button class="detail-close" @click="chat.selectRole(chat.selectedRole.id)" aria-label="关闭">
            <svg width="10" height="10" viewBox="0 0 10 10" fill="none">
              <path d="M2 2L8 8M8 2L2 8" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>
            </svg>
          </button>
        </div>
        <p class="detail-desc">{{ chat.selectedRole.description }}</p>
        <div v-if="chat.selectedRole.mentalModels?.length" class="model-strip">
          <button
            v-for="model in chat.selectedRole.mentalModels"
            :key="model"
            class="model-chip"
            :class="{ 'is-on': isModelSelected(chat.selectedRole, model) }"
            @click="chat.toggleMentalModel(chat.selectedRole, model)"
          >{{ model }}</button>
        </div>
        <dl class="detail-grid">
          <div>
            <dt>诚实边界</dt>
            <dd>{{ chat.selectedRole.limitation || '暂无' }}</dd>
          </div>
          <div>
            <dt>发言数</dt>
            <dd>{{ chat.messagesForRole.length }}</dd>
          </div>
        </dl>
      </div>
    </Transition>
  </aside>

  <Transition name="fade">
    <div v-if="chat.state.showLeftDrawer" class="panel-overlay" @click="chat.toggleLeftDrawer()"></div>
  </Transition>
</template>

<script setup>
import { inject, computed } from 'vue'

const chat = inject('chat')

function isChosen(role) {
  return chat.chosenSet.has(role.id)
}

function chosenIndex(role) {
  return chat.state.selectedCharacterIds.indexOf(role.id) + 1
}

const selectedOrderNames = computed(() => {
  return chat.state.selectedCharacterIds
    .map(id => chat.state.characters.find(r => r.id === id))
    .filter(Boolean)
    .map((r, i) => `${i + 1}.${r.nameCN || r.name}`)
    .join(' ')
})

function isModelSelected(role, model) {
  const name = role.nameCN || role.name
  return (chat.state.selectedMentalModels[name] || []).includes(model)
}

function initial(role) {
  const src = role.nameCN || role.name || ''
  return src.charAt(0)
}

function avatarBg(role) {
  return isChosen(role) ? (role.color || '#111111') : 'transparent'
}

function avatarFg(role) {
  return isChosen(role) ? '#fff' : 'var(--ink-2)'
}
</script>

<style scoped>
.role-panel {
  width: 280px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  background: var(--surface-1);
  border: 1px solid var(--line);
  border-radius: var(--radius-3);
  box-shadow: var(--shadow-1);
  overflow: hidden;
}

.panel-head {
  padding: var(--space-4) var(--space-4) var(--space-3);
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}
.head-row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
}
.panel-label {
  font-size: 15px;
  font-weight: 600;
  letter-spacing: -0.01em;
  color: var(--ink-1);
}
.panel-count {
  font-size: 12px;
  color: var(--ink-3);
  font-variant-numeric: tabular-nums;
}
.count-divider {
  margin: 0 4px;
  color: var(--ink-4);
}

.ghost-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 0 12px;
  height: 30px;
  border: 1px dashed var(--line-strong);
  border-radius: var(--radius-pill);
  background: transparent;
  color: var(--ink-2);
  font-size: 12px;
  font-weight: 500;
  align-self: flex-start;
  transition: color 0.15s ease, border-color 0.15s ease, background 0.15s ease;
}
.ghost-btn:hover {
  color: var(--ink-1);
  border-color: var(--ink-2);
  background: var(--surface-2);
}

.speak-order {
  font-size: 11px;
  color: var(--ink-3);
  line-height: 1.45;
}

/* ---- Search row ---- */
.panel-search {
  position: relative;
  margin: 0 var(--space-4) var(--space-3);
  display: grid;
  grid-template-columns: 1fr 96px;
  gap: 6px;
}
.search-icon {
  position: absolute;
  left: 10px;
  top: 50%;
  transform: translateY(-50%);
  color: var(--ink-4);
  pointer-events: none;
}
.panel-search input {
  height: 32px;
  padding: 0 10px 0 28px;
  background: var(--surface-2);
  border: 1px solid transparent;
  border-radius: var(--radius-1);
  font-size: 12.5px;
  color: var(--ink-1);
  transition: border-color 0.15s ease, background 0.15s ease;
}
.panel-search input::placeholder {
  color: var(--ink-4);
}
.panel-search input:focus {
  background: var(--surface-1);
  border-color: var(--line-strong);
}
.domain-select {
  height: 32px;
  border: 1px solid transparent;
  border-radius: var(--radius-1);
  background: var(--surface-2);
  padding: 0 8px;
  font-size: 12px;
  color: var(--ink-2);
  appearance: none;
  background-image: linear-gradient(45deg, transparent 50%, var(--ink-3) 50%),
                    linear-gradient(135deg, var(--ink-3) 50%, transparent 50%);
  background-position: calc(100% - 12px) 14px, calc(100% - 8px) 14px;
  background-size: 4px 4px;
  background-repeat: no-repeat;
  padding-right: 20px;
}
.domain-select:focus {
  background-color: var(--surface-1);
  border-color: var(--line-strong);
}

/* ---- Scroll list ---- */
.role-scroll {
  flex: 1;
  overflow-y: auto;
  padding: 0 var(--space-2) var(--space-2);
  min-height: 0;
}

.role-card {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 10px;
  text-align: left;
  border-radius: var(--radius-1);
  border: 1px solid transparent;
  transition: background 0.15s ease, border-color 0.15s ease;
  position: relative;
}
.role-card + .role-card {
  margin-top: 2px;
}
.role-card:hover {
  background: var(--surface-2);
}
.role-card.is-active {
  background: var(--surface-2);
  border-color: var(--line-strong);
}
.role-card.is-speaking::before {
  content: '';
  position: absolute;
  left: 2px;
  top: 10px;
  bottom: 10px;
  width: 2px;
  background: var(--accent);
  border-radius: 2px;
}

.role-avatar {
  width: 30px;
  height: 30px;
  border-radius: 999px;
  display: grid;
  place-items: center;
  font-size: 12px;
  font-weight: 600;
  letter-spacing: -0.02em;
  border: 1px solid var(--line);
  flex-shrink: 0;
  transition: background 0.2s ease, color 0.2s ease;
}

.role-meta {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  line-height: 1.35;
}
.role-name {
  font-size: 13px;
  font-weight: 500;
  color: var(--ink-1);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.role-field {
  font-size: 11px;
  color: var(--ink-4);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* ---- Order index ---- */
.role-index {
  width: 22px;
  height: 22px;
  border-radius: 999px;
  border: 1px solid var(--line-strong);
  background: transparent;
  display: grid;
  place-items: center;
  color: var(--ink-3);
  font-size: 11px;
  font-weight: 600;
  transition: background 0.15s ease, color 0.15s ease, border-color 0.15s ease;
  flex-shrink: 0;
}
.role-index svg {
  color: var(--ink-4);
}
.role-index.is-on {
  background: var(--ink-1);
  color: #fff;
  border-color: var(--ink-1);
}

/* ---- Detail drawer ---- */
.role-detail {
  border-top: 1px solid var(--line);
  padding: var(--space-4);
  background: var(--surface-0);
}
.detail-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}
.detail-label {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.06em;
  color: var(--ink-3);
  text-transform: uppercase;
}
.detail-close {
  width: 20px;
  height: 20px;
  border-radius: 4px;
  color: var(--ink-4);
  display: grid;
  place-items: center;
}
.detail-close:hover {
  color: var(--ink-1);
  background: var(--surface-2);
}
.detail-desc {
  font-size: 12.5px;
  color: var(--ink-2);
  line-height: 1.6;
  margin-bottom: 10px;
}
.model-strip {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin: 8px 0 12px;
}
.model-chip {
  padding: 3px 8px;
  border-radius: var(--radius-pill);
  background: var(--surface-2);
  color: var(--ink-2);
  font-size: 11px;
  transition: background 0.15s ease, color 0.15s ease;
}
.model-chip.is-on {
  background: var(--ink-1);
  color: #fff;
}

.detail-grid {
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 8px 16px;
  font-size: 11px;
}
.detail-grid dt {
  color: var(--ink-4);
  margin-bottom: 2px;
}
.detail-grid dd {
  color: var(--ink-2);
  font-size: 12px;
  line-height: 1.5;
}

/* ---- Slide-up transition ---- */
.slide-up-enter-active,
.slide-up-leave-active {
  transition: opacity 0.2s ease, max-height 0.25s var(--ease-out);
  overflow: hidden;
}
.slide-up-enter-from,
.slide-up-leave-to {
  opacity: 0;
  max-height: 0;
}
.slide-up-enter-to,
.slide-up-leave-from {
  opacity: 1;
  max-height: 360px;
}

/* ---- 抽屉/响应式 ---- */
.panel-overlay {
  display: none;
}

@media (max-width: 768px) {
  .role-panel {
    position: fixed;
    left: 0;
    top: var(--topbar-h);
    bottom: 0;
    width: min(320px, 86vw);
    border-radius: 0;
    border-left: 0;
    border-top: 0;
    border-bottom: 0;
    box-shadow: var(--shadow-3);
    z-index: 50;
    transform: translateX(-100%);
    transition: transform 0.32s var(--ease-out);
  }
  .role-panel.is-open {
    transform: translateX(0);
  }
  .panel-overlay {
    display: block;
    position: fixed;
    inset: var(--topbar-h) 0 0;
    background: rgba(17, 17, 17, 0.32);
    backdrop-filter: blur(2px);
    z-index: 49;
  }
}
</style>
