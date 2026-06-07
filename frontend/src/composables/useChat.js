import { computed, reactive } from 'vue'
import * as api from '../data/index.js'

const defaultModelConfig = {
  providerName: 'DeepSeek',
  apiKey: '',
  baseUrl: 'https://api.deepseek.com',
  modelId: 'deepseek-chat',
  temperature: 0.8,
  maxTokens: 8192,
  timeoutSeconds: 60,
  stream: true,
  enableThinking: true,
  persistLocal: false,
  testStatus: 'idle',
  testMessage: '',
}

const state = reactive({
  characters: [],
  charactersLoaded: false,
  charactersError: null,
  conversations: [],
  conversationsLoaded: false,
  reports: [],
  reportsLoaded: false,
  topicPresets: [],
  presetsLoaded: false,
  sessionId: null,
  topic: '',
  reportContent: '',
  activeReportId: null,
  speakingOrder: [],
  serverCurrentRound: 0,
  viewingRound: 1,
  totalRounds: 5,
  messages: [],
  sessionStatus: 'idle',
  selectedRoleId: null,
  selectedMessageId: null,
  selectedCharacterIds: [],
  selectedMentalModels: {},
  roleSearchText: '',
  roleDomainFilter: '全部',
  isStreaming: false,
  isFullscreen: false,
  showLeftDrawer: false,
  showRightDrawer: false,
  speakingRoleId: null,
  streamingSpeaker: null,
  streamingStage: '',
  streamBuffer: '',
  showModelConfig: false,
  showDistillPanel: false,
  apiError: null,
  modelConfig: { ...defaultModelConfig },
})

let eventSource = null

/** 角色名 → 颜色 / 显示名 的 O(1) 索引，避免模板内循环查找 */
const roleColorMap = computed(() => {
  const map = {}
  for (const r of state.characters) {
    map[r.id] = r.color || '#2563EB'
    if (r.nameCN) map[r.nameCN] = r.color || '#2563EB'
    if (r.name) map[r.name] = r.color || '#2563EB'
  }
  return map
})

const roleNameMap = computed(() => {
  const map = {}
  for (const r of state.characters) {
    map[r.id] = r.nameCN || r.name
    if (r.nameCN) map[r.nameCN] = r.nameCN
    if (r.name) map[r.name] = r.nameCN || r.name
  }
  return map
})

const chosenSet = computed(() => new Set(state.selectedCharacterIds))

/* ---- helpers ---- */

function toModelPayload() {
  const cfg = state.modelConfig
  if (!cfg.apiKey || !cfg.baseUrl || !cfg.modelId) return null
  return {
    provider_name: cfg.providerName,
    api_key: cfg.apiKey,
    base_url: cfg.baseUrl,
    model_id: cfg.modelId,
    temperature: Number(cfg.temperature) || 0.8,
    max_tokens: Number(cfg.maxTokens) || 800,
    timeout_seconds: Number(cfg.timeoutSeconds) || 60,
    stream: Boolean(cfg.stream),
    enable_thinking: Boolean(cfg.enableThinking),
  }
}

function maskKey(key) {
  if (!key) return '未配置'
  if (key.length <= 8) return '***'
  return `${key.slice(0, 3)}***${key.slice(-4)}`
}

async function safeLoad(fn, setLoaded) {
  try { await fn() } catch (e) { /* error surfaced via apiError in caller */ }
  finally { if (setLoaded) setLoaded() }
}

function selectedCharacterNames() {
  return state.selectedCharacterIds
    .map(id => state.characters.find(role => role.id === id))
    .filter(Boolean)
    .map(role => role.nameCN || role.name)
}

/* ---- data loading ---- */

async function loadCharacters() {
  state.charactersLoaded = false
  state.charactersError = null
  try {
    state.characters = await api.fetchCharacters()
    if (state.selectedCharacterIds.length === 0) {
      state.selectedCharacterIds = state.characters.slice(0, 3).map(r => r.id)
    }
  } catch (e) {
    state.charactersError = e.message
  } finally {
    state.charactersLoaded = true
  }
}

async function loadConversations() {
  try { state.conversations = (await api.fetchConversations()).conversations || [] }
  catch (e) { state.apiError = e.message }
  finally { state.conversationsLoaded = true }
}

async function loadReports() {
  try { state.reports = (await api.fetchReports()).reports || [] }
  catch (e) { state.apiError = e.message }
  finally { state.reportsLoaded = true }
}

async function loadTopicPresets() {
  try { state.topicPresets = (await api.fetchTopicPresets()).presets || [] }
  catch (e) { state.apiError = e.message }
  finally { state.presetsLoaded = true }
}

async function initData() {
  const savedConfig = localStorage.getItem('roundtable_model_config')
  if (savedConfig) {
    try { Object.assign(state.modelConfig, JSON.parse(savedConfig), { apiKey: '' }) }
    catch { localStorage.removeItem('roundtable_model_config') }
  }
  await Promise.all([loadCharacters(), loadConversations(), loadReports(), loadTopicPresets()])
}

/* ---- model config ---- */

async function testCurrentModelConfig() {
  const payload = toModelPayload()
  if (!payload) {
    state.modelConfig.testStatus = 'failed'
    state.modelConfig.testMessage = '请填写 API Key、Base URL 和 Model ID'
    return
  }
  state.modelConfig.testStatus = 'testing'
  state.modelConfig.testMessage = ''
  try {
    const result = await api.testModelConfig(payload)
    state.modelConfig.testStatus = 'success'
    state.modelConfig.testMessage = `${result.message} · ${result.latency_ms}ms`
    if (state.modelConfig.persistLocal) {
      const { apiKey, ...safeConfig } = state.modelConfig
      localStorage.setItem('roundtable_model_config', JSON.stringify(safeConfig))
    }
  } catch (e) {
    state.modelConfig.testStatus = 'failed'
    state.modelConfig.testMessage = e.message
  }
}

/* ---- sessions ---- */

async function startNewSession(topic) {
  const characters = selectedCharacterNames()
  if (characters.length < 2) {
    state.apiError = '至少选择 2 个真实角色才能开始圆桌讨论'
    return null
  }
  state.sessionStatus = 'loading'
  state.apiError = null
  try {
    const data = await api.startChat({
      topic: topic.trim(),
      characters,
      selected_mental_models: state.selectedMentalModels,
      model_config: toModelPayload(),
      allow_research: true,
      max_rounds: 5,
    })
    state.sessionId = data.session_id
    state.topic = data.topic
    state.speakingOrder = data.speaking_order
    state.serverCurrentRound = 0
    state.viewingRound = 1
    state.totalRounds = data.max_rounds
    state.messages = []
    state.reportContent = ''
    state.sessionStatus = 'setup'
    // 自动开始流式讨论
    startStreamingRound()
    return data
  } catch (e) {
    state.apiError = e.message
    state.sessionStatus = 'idle'
    throw e
  }
}

function applySpeech(s) {
  state.messages.push({
    id: `live-${s.round}-${s.speaker}-${state.messages.length}`,
    roleId: s.speaker,
    round: s.round,
    type: 'opinion',
    content: s.content,
    timestamp: s.timestamp || new Date().toLocaleTimeString('zh-CN', { hour12: false }),
    mentalModels: s.mental_models || [],
    changedPosition: s.changed_position || false,
    researchRequest: s.research_request || null,
  })
}

async function loadHistoricalConversation(conversationId) {
  closeStream()
  state.sessionStatus = 'loading'
  state.apiError = null
  try {
    const data = await api.fetchConversation(conversationId)
    const meta = data.metadata || {}
    const speeches = data.speeches || []
    state.sessionId = conversationId
    state.topic = meta.topic || ''
    state.speakingOrder = meta.characters || []
    state.serverCurrentRound = meta.rounds_completed || 0
    state.viewingRound = Math.max(meta.rounds_completed || 1, 1)
    state.totalRounds = Math.max(meta.rounds_completed || 5, 5)
    state.messages = speeches.map((s, i) => ({
      id: `hist-${i}`,
      roleId: s.speaker,
      round: s.round,
      type: s.type || 'opinion',
      content: s.content,
      timestamp: s.timestamp || '',
      mentalModels: s.mental_models || [],
      changedPosition: s.changed_position || false,
    }))
    state.sessionStatus = 'complete'
    state.reportContent = ''
    return data
  } catch (e) {
    state.apiError = e.message
    state.sessionStatus = 'idle'
    throw e
  }
}

async function triggerNextRound() {
  if (!state.sessionId || !['setup', 'running'].includes(state.sessionStatus)) return
  closeStream()
  state.sessionStatus = 'loading'
  state.apiError = null
  try {
    const data = await api.nextRound(state.sessionId, toModelPayload())
    for (const speech of data.new_speeches || []) applySpeech(speech)
    state.serverCurrentRound = data.round || state.serverCurrentRound
    state.viewingRound = state.serverCurrentRound || 1
    if (state.serverCurrentRound >= state.totalRounds) {
      state.sessionStatus = 'complete'
    } else {
      state.sessionStatus = 'running'
    }
    if (data.errors?.length) {
      state.apiError = data.errors.map(e => `${e.speaker}: ${e.error}`).join('; ')
    }
    return data
  } catch (e) {
    state.apiError = e.message
    state.sessionStatus = state.serverCurrentRound > 0 ? 'running' : 'setup'
    throw e
  }
}

/* ---- SSE streaming ---- */

async function startStreamingRound() {
  if (!state.sessionId || !['setup', 'running'].includes(state.sessionStatus)) return
  closeStream()
  state.apiError = null
  state.isStreaming = true
  state.sessionStatus = 'running'

  // 确保后端使用最新的模型配置
  const payload = toModelPayload()
  if (payload) {
    try { await api.updateSessionModel(state.sessionId, payload) } catch {}
  }

  eventSource = api.createChatEventSource(state.sessionId)
  eventSource.onmessage = event => {
    let data
    try { data = JSON.parse(event.data) } catch { return }
    if (data.type === 'round_started') {
      state.serverCurrentRound = data.round
      state.viewingRound = data.round
    }
    if (data.type === 'speaker_started') {
      state.streamingSpeaker = data.speaker
      state.speakingRoleId = data.speaker
      state.streamBuffer = ''
    }
    if (data.type === 'thinking') state.streamingStage = data.stage
    if (data.type === 'thinking_token') {
      state.streamingStage = '模型思考中'
    }
    if (data.type === 'token') state.streamBuffer += data.content
    if (data.type === 'speech_completed') {
      applySpeech(data.speech)
      state.streamBuffer = ''
      state.streamingStage = ''
    }
    if (data.type === 'error') {
      state.apiError = `${data.speaker || '系统'}: ${data.message}`
      state.streamBuffer = ''
    }
    if (data.type === 'round_completed') {
      state.serverCurrentRound = data.round
      state.viewingRound = data.round
      if (data.round >= state.totalRounds) {
        state.sessionStatus = 'complete'
        closeStream()
      } else if (!data.has_research) {
        // 没有调研请求，自动进入下一轮
        closeStream()
        setTimeout(() => startStreamingRound(), 400)
      }
      // 有调研请求时不自动继续，等待 research_result 事件
    }
    if (data.type === 'research_requested') {
      state.apiError = data.message
    }
    if (data.type === 'research_result') {
      state.apiError = null
      // 把调研结果作为系统消息加入聊天
      state.messages.push({
        id: `research-${state.messages.length}`,
        roleId: '系统',
        round: state.serverCurrentRound,
        type: 'research',
        content: data.announcement,
        timestamp: new Date().toLocaleTimeString('zh-CN', { hour12: false }),
      })
      closeStream()
      // 调研完成，继续下一轮
      if (state.sessionStatus !== 'complete') {
        setTimeout(() => startStreamingRound(), 600)
      }
    }
    if (data.type === 'session_converged') {
      state.sessionStatus = 'complete'
      closeStream()
    }
  }
  eventSource.onerror = () => {
    state.isStreaming = false
    state.streamingStage = ''
    state.speakingRoleId = null
    closeStream()
  }
}

function closeStream() {
  if (eventSource) { eventSource.close(); eventSource = null }
  state.isStreaming = false
  state.streamingSpeaker = null
  state.speakingRoleId = null
}

/* ---- append / add / end ---- */

async function appendQuestion(question) {
  if (!state.sessionId) return
  try {
    const result = await api.appendQuestion(state.sessionId, question, state.speakingOrder)
    state.apiError = `已追加问题 ${result.round_label}。生成发言请继续启动下一轮。`
    return result
  } catch (e) {
    state.apiError = e.message
    throw e
  }
}

async function addSelectedCharacters(characterIds) {
  if (!state.sessionId || !characterIds?.length) return
  const names = characterIds
    .map(id => state.characters.find(role => role.id === id))
    .filter(Boolean)
    .map(role => role.nameCN || role.name)
  if (!names.length) return
  try {
    return await api.addCharacters(state.sessionId, names)
  } catch (e) {
    state.apiError = e.message
    throw e
  }
}

async function endSession() {
  if (!state.sessionId) return
  try {
    const data = await api.finalizeChat(state.sessionId)
    state.sessionStatus = 'complete'
    state.reportContent = data.report_content || ''
    await loadReports()
    return data
  } catch (e) {
    state.apiError = e.message
    throw e
  }
}

async function openReport(reportId) {
  try {
    const data = await api.fetchReport(reportId)
    state.activeReportId = reportId
    state.reportContent = data.content || ''
  } catch (e) {
    state.apiError = e.message
  }
}

/* ---- computeds ---- */

const filteredRoles = computed(() => {
  const keyword = state.roleSearchText.trim().toLowerCase()
  const domain = state.roleDomainFilter
  if (!keyword && domain === '全部') return state.characters
  return state.characters.filter(role => {
    const domainOk = domain === '全部' || (role.domains || []).includes(domain)
    const kwOk = !keyword || [role.name, role.nameCN, role.field, ...(role.mentalModels || [])].join(' ').toLowerCase().includes(keyword)
    return domainOk && kwOk
  })
})

const availableDomains = computed(() => ['全部', ...new Set(state.characters.flatMap(r => r.domains || []))])

const selectedRole = computed(() => {
  if (!state.selectedRoleId) return null
  return state.characters.find(r => r.id === state.selectedRoleId || r.name === state.selectedRoleId || r.nameCN === state.selectedRoleId) || null
})

const currentRoundMessages = computed(() =>
  state.sessionStatus === 'complete'
    ? state.messages
    : state.messages.filter(m => m.round === state.viewingRound)
)

const messagesForRole = computed(() =>
  state.selectedRoleId ? state.messages.filter(m => m.roleId === state.selectedRoleId) : []
)

const activeRoles = computed(() => {
  if (state.sessionStatus === 'idle') return []
  return state.speakingOrder
    .map(name => state.characters.find(r => r.nameCN === name || r.name === name))
    .filter(Boolean)
})

const roundProgress = computed(() =>
  Array.from({ length: state.totalRounds }, (_, i) => ({
    round: i + 1,
    status: i + 1 < state.serverCurrentRound ? 'done' : i + 1 === state.serverCurrentRound ? 'active' : 'waiting',
  }))
)

const modelConfigured = computed(() => Boolean(toModelPayload()))
const maskedApiKey = computed(() => maskKey(state.modelConfig.apiKey))

/* ---- UI actions ---- */

function selectRole(roleId) { state.selectedRoleId = state.selectedRoleId === roleId ? null : roleId }
function highlightMessage(messageId) { state.selectedMessageId = state.selectedMessageId === messageId ? null : messageId }

function toggleCharacterSelection(roleId) {
  if (chosenSet.value.has(roleId)) {
    state.selectedCharacterIds = state.selectedCharacterIds.filter(id => id !== roleId)
  } else {
    state.selectedCharacterIds.push(roleId)
  }
}

function toggleMentalModel(role, model) {
  const name = role.nameCN || role.name
  const cur = state.selectedMentalModels[name] || []
  state.selectedMentalModels[name] = cur.includes(model) ? cur.filter(i => i !== model) : [...cur, model]
}

function switchRound(round) {
  if (round >= 1 && round <= state.totalRounds) {
    state.viewingRound = round
  }
}

function prevRound() { if (state.viewingRound > 1) switchRound(state.viewingRound - 1) }
function nextRound() { if (state.viewingRound < state.totalRounds) switchRound(state.viewingRound + 1) }

function toggleFullscreen() {
  if (!document.fullscreenElement) { document.documentElement.requestFullscreen(); state.isFullscreen = true }
  else { document.exitFullscreen(); state.isFullscreen = false }
}

function toggleLeftDrawer() { state.showLeftDrawer = !state.showLeftDrawer }
function toggleRightDrawer() { state.showRightDrawer = !state.showRightDrawer }
function toggleModelConfig() { state.showModelConfig = !state.showModelConfig }
function toggleDistillPanel() { state.showDistillPanel = !state.showDistillPanel }
function clearError() { state.apiError = null }

/* ---- export ---- */

export function useChat() {
  return {
    state,
    filteredRoles,
    availableDomains,
    activeRoles,
    currentRoundMessages,
    messagesForRole,
    selectedRole,
    roundProgress,
    modelConfigured,
    maskedApiKey,
    roleColorMap,
    roleNameMap,
    chosenSet,
    loadCharacters, loadConversations, loadReports, loadTopicPresets, initData,
    testCurrentModelConfig, startNewSession, loadHistoricalConversation,
    triggerNextRound, startStreamingRound, closeStream,
    appendQuestion, addSelectedCharacters, endSession, openReport,
    reportDownloadUrl: api.reportDownloadUrl,
    conversationDownloadUrl: api.conversationDownloadUrl,
    selectRole, toggleCharacterSelection, toggleMentalModel, highlightMessage,
    switchRound, nextRound, prevRound,
    toggleFullscreen, toggleLeftDrawer, toggleRightDrawer, toggleModelConfig, toggleDistillPanel, clearError,
    getModelConfig: toModelPayload,
  }
}
