/**
 * API 客户端 —— 所有数据均来自真实后端 API
 * 后端地址：http://localhost:8520
 */

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8520'

async function request(path, options = {}) {
  const url = `${API_BASE}${path}`
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  })
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: res.statusText }))
    const detail = error.detail || error.error || `HTTP ${res.status}`
    throw new Error(typeof detail === 'string' ? detail : JSON.stringify(detail))
  }
  return res.json()
}

/** 角色颜色映射（基于真实角色名） */
const CHARACTER_COLORS = {
  '乔布斯': '#5C6BC0',
  '马斯克': '#EF5350',
  '芒格': '#FFA726',
  '费曼': '#26A69A',
  'Naval': '#F06292',
  '塔勒布': '#78909C',
  '张一鸣': '#42A5F5',
  '马化腾': '#66BB6A',
  'Paul Graham': '#AB47BC',
  'Ilya Sutskever': '#FF7043',
  'Karpathy': '#29B6F6',
  '特朗普': '#EC407A',
  '马云': '#FFCA28',
  '雷军': '#8D6E63',
  'Sam Altman': '#7E57C2',
  '蔡浩宇': '#4DB6AC',
  '刘伟': '#9CCC65',
  'Sam Altman 2': '#7986CB',
  '孙宇晨': '#FF8A65',
  '张雪峰': '#A1887F',
}

/** 获取所有可选角色 */
export async function fetchCharacters() {
  const data = await request('/api/characters')
  return data.characters.map(c => ({
    id: c.skill_dir,
    name: c.english_name,
    nameCN: c.name,
    color: CHARACTER_COLORS[c.name] || '#2563EB',
    description: c.style_brief,
    field: c.domains.slice(0, 2).join(' / '),
    domains: c.domains,
    mentalModels: c.mental_models,
    limitation: c.limitation_brief,
    firstSpeakerTopics: c.first_speaker_topics,
  }))
}

/** 获取角色详情（含 SKILL.md 预览） */
export async function fetchCharacterDetail(name) {
  return request(`/api/characters/${encodeURIComponent(name)}`)
}

/** 获取预设话题 */
export async function fetchTopicPresets() {
  return request('/api/topics/presets')
}

/** 获取历史对话列表 */
export async function fetchConversations() {
  return request('/api/conversations')
}

/** 获取单个对话的完整数据 */
export async function fetchConversation(conversationId) {
  return request(`/api/conversations/${conversationId}`)
}

/** 获取报告列表 */
export async function fetchReports() {
  return request('/api/reports')
}

/** 获取单个报告内容 */
export async function fetchReport(reportId) {
  return request(`/api/reports/${reportId}`)
}

/** 测试模型配置 */
export async function testModelConfig(config) {
  return request('/api/model/test', {
    method: 'POST',
    body: JSON.stringify(config),
  })
}

/** 启动新群聊会话 */
export async function startChat(payload) {
  return request('/api/chat/start', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

/** 获取会话状态 */
export async function getSessionStatus(sessionId) {
  return request(`/api/chat/${sessionId}/status`)
}

/** 触发下一轮讨论（含 LLM 生成发言，可携带模型配置） */
export async function nextRound(sessionId, modelConfig = null) {
  return request(`/api/chat/${sessionId}/next-round`, {
    method: 'POST',
    body: JSON.stringify({ model_config: modelConfig }),
  })
}

/** 创建讨论 SSE 连接 */
export function createChatEventSource(sessionId) {
  return new EventSource(`${API_BASE}/api/chat/${sessionId}/stream`)
}

/** 更新会话模型配置 */
export async function updateSessionModel(sessionId, config) {
  return request(`/api/chat/${sessionId}/update-model`, {
    method: 'POST',
    body: JSON.stringify(config),
  })
}

/** 追加问题 */
export async function appendQuestion(sessionId, question, targetCharacters = []) {
  return request(`/api/chat/${sessionId}/append`, {
    method: 'POST',
    body: JSON.stringify({ question, target_characters: targetCharacters }),
  })
}

/** 新增角色 */
export async function addCharacters(sessionId, characters) {
  return request(`/api/chat/${sessionId}/add-characters`, {
    method: 'POST',
    body: JSON.stringify({ characters, entry_mode: 'respond_to_existing_disagreement' }),
  })
}

/** 报告下载地址 */
export function reportDownloadUrl(reportId) {
  return `${API_BASE}/api/reports/${encodeURIComponent(reportId)}/download`
}

/** 会话 JSON 下载地址 */
export function conversationDownloadUrl(conversationId) {
  return `${API_BASE}/api/conversations/${encodeURIComponent(conversationId)}/download`
}

/** 校验 SKILL.md 内容结构 */
export async function validateSkill(content) {
  return request('/api/characters/validate-skill', {
    method: 'POST',
    body: JSON.stringify({ content }),
  })
}

/** 保存蒸馏角色 */
export async function saveCharacter(payload) {
  return request('/api/characters/save', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

/** 自动蒸馏角色（输入人名+会话ID，LLM 自动生成 SKILL.md） */
export async function distillCharacter(payload) {
  return request('/api/distill', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

/** 刷新角色列表 */
export async function reloadCharacters() {
  return request('/api/characters/reload')
}

/** 结束会话并生成报告 */
export async function finalizeChat(sessionId) {
  return request(`/api/chat/${sessionId}/finalize`, { method: 'POST' })
}

/** 健康检查 */
export async function healthCheck() {
  return request('/api/health')
}
