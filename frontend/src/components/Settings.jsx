import { useState, useEffect } from 'react'
import axios from 'axios'

const API_BASE = 'http://127.0.0.1:8000'

function Settings({ isOpen, onClose, onSave }) {
  const [settings, setSettings] = useState({
    api_key: '',
    base_url: 'https://dashscope.aliyuncs.com/compatible-mode/v1',
    chat_model: 'qwen3.5-plus',
    embedding_model: 'qwen3-vl-embedding',
    models: '',
    system_prompt: '',
    temperature: 0.7,
    top_p: 0.9
  })
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState('')

  useEffect(() => {
    if (isOpen) {
      fetchSettings()
    }
  }, [isOpen])

  const fetchSettings = async () => {
    try {
      const res = await axios.get(`${API_BASE}/api/settings`)
      setSettings({
        api_key: '',
        base_url: res.data.base_url,
        chat_model: res.data.chat_model,
        embedding_model: res.data.embedding_model,
        models: res.data.models ? res.data.models.join(',') : '',
        system_prompt: res.data.system_prompt || '',
        temperature: res.data.temperature || 0.7,
        top_p: res.data.top_p || 0.9
      })
    } catch (err) {
      console.error('获取设置失败:', err)
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setMessage('')

    try {
      // 只发送非空字段
      const data = {}
      if (settings.api_key) data.api_key = settings.api_key
      if (settings.base_url) data.base_url = settings.base_url
      if (settings.chat_model) data.chat_model = settings.chat_model
      if (settings.embedding_model) data.embedding_model = settings.embedding_model
      if (settings.models) data.models = settings.models.split(',').map(m => m.trim()).filter(m => m)
      if (settings.system_prompt) data.system_prompt = settings.system_prompt
      if (settings.temperature !== null && settings.temperature !== undefined) data.temperature = settings.temperature
      if (settings.top_p !== null && settings.top_p !== undefined) data.top_p = settings.top_p

      await axios.post(`${API_BASE}/api/settings`, data)
      setMessage('设置已保存')
      if (onSave) onSave()
      setTimeout(() => {
        onClose()
        setMessage('')
      }, 1500)
    } catch (err) {
      setMessage('保存失败: ' + (err.response?.data?.detail || err.message))
    } finally {
      setLoading(false)
    }
  }

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg shadow-xl w-full max-w-lg mx-4 max-h-[90vh] overflow-y-auto">
        <div className="flex justify-between items-center p-4 border-b">
          <h2 className="text-lg font-semibold">设置</h2>
          <button
            onClick={onClose}
            className="text-gray-500 hover:text-gray-700"
          >
            ✕
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-4 space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              API Key
            </label>
            <input
              type="password"
              value={settings.api_key}
              onChange={(e) => setSettings({ ...settings, api_key: e.target.value })}
              placeholder="留空则不更改"
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Base URL
            </label>
            <input
              type="text"
              value={settings.base_url}
              onChange={(e) => setSettings({ ...settings, base_url: e.target.value })}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              聊天模型
            </label>
            <input
              type="text"
              value={settings.chat_model}
              onChange={(e) => setSettings({ ...settings, chat_model: e.target.value })}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              向量模型
            </label>
            <input
              type="text"
              value={settings.embedding_model}
              onChange={(e) => setSettings({ ...settings, embedding_model: e.target.value })}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              可用模型列表
            </label>
            <input
              type="text"
              value={settings.models}
              onChange={(e) => setSettings({ ...settings, models: e.target.value })}
              placeholder="多个模型用逗号分隔，如: gpt-4o,qwen3.5-plus"
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <p className="text-xs text-gray-500 mt-1">多个模型用逗号分隔，聊天时可快速切换</p>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              系统提示词
            </label>
            <textarea
              value={settings.system_prompt}
              onChange={(e) => setSettings({ ...settings, system_prompt: e.target.value })}
              placeholder="你是一个有帮助的AI助手..."
              rows={3}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              温度 (Temperature)
            </label>
            <input
              type="number"
              step="0.1"
              min="0"
              max="2"
              value={settings.temperature}
              onChange={(e) => setSettings({ ...settings, temperature: parseFloat(e.target.value) })}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <p className="text-xs text-gray-500 mt-1">控制输出的随机性，值越高回答越有创意，值越低回答越稳定 (0-2)</p>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Top P
            </label>
            <input
              type="number"
              step="0.1"
              min="0"
              max="1"
              value={settings.top_p}
              onChange={(e) => setSettings({ ...settings, top_p: parseFloat(e.target.value) })}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <p className="text-xs text-gray-500 mt-1">核采样参数，控制词汇选择范围，值越小选择的词汇越少、越确定 (0-1)</p>
          </div>

          {message && (
            <div className={`p-2 rounded ${message.includes('失败') ? 'bg-red-100 text-red-700' : 'bg-green-100 text-green-700'}`}>
              {message}
            </div>
          )}

          <div className="flex justify-end space-x-3 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 text-gray-700 bg-gray-100 rounded-md hover:bg-gray-200"
            >
              取消
            </button>
            <button
              type="submit"
              disabled={loading}
              className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50"
            >
              {loading ? '保存中...' : '保存'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

export default Settings