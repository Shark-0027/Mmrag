import { useState, useEffect } from 'react'
import axios from 'axios'

function KnowledgeBases() {
  const [knowledgeBases, setKnowledgeBases] = useState([])
  const [loading, setLoading] = useState(true)
  const [showModal, setShowModal] = useState(false)
  const [showSettingsModal, setShowSettingsModal] = useState(false)
  const [editingKB, setEditingKB] = useState(null)
  const [settingsKB, setSettingsKB] = useState(null)
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    type: 'independent'
  })
  const [settingsData, setSettingsData] = useState({
    chat_model: 'gpt-4o',
    embedding_model: 'text-embedding-v3',
    system_prompt: '',
    temperature: 0.7,
    top_p: 0.9
  })
  const [availableModels, setAvailableModels] = useState(['gpt-4o', 'gpt-4o-mini', 'qwen2.5'])

  useEffect(() => {
    fetchKnowledgeBases()
    fetchSettings()
  }, [])

  const fetchKnowledgeBases = async () => {
    try {
      const response = await axios.get('/api/knowledge-bases')
      setKnowledgeBases(response.data)
    } catch (error) {
      console.error('获取知识库列表失败:', error)
    } finally {
      setLoading(false)
    }
  }

  const fetchSettings = async () => {
    try {
      const response = await axios.get('/api/settings')
      if (response.data.models && response.data.models.length > 0) {
        setAvailableModels(response.data.models)
      }
      if (response.data.chat_model) {
        setSettingsData(prev => ({
          ...prev,
          chat_model: response.data.chat_model,
          system_prompt: response.data.system_prompt || '',
          temperature: response.data.temperature || 0.7,
          top_p: response.data.top_p || 0.9
        }))
      }
    } catch (error) {
      console.error('获取设置失败:', error)
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    try {
      if (editingKB) {
        await axios.put(`/api/knowledge-bases/${editingKB.id}`, formData)
      } else {
        await axios.post('/api/knowledge-bases', formData)
      }
      setShowModal(false)
      setEditingKB(null)
      setFormData({ name: '', description: '', type: 'independent' })
      fetchKnowledgeBases()
    } catch (error) {
      console.error('保存知识库失败:', error)
      alert('保存失败')
    }
  }

  const handleDelete = async (kb) => {
    if (!confirm(`确定要删除知识库 "${kb.name}" 吗？`)) return
    try {
      await axios.delete(`/api/knowledge-bases/${kb.id}`)
      fetchKnowledgeBases()
    } catch (error) {
      console.error('删除知识库失败:', error)
      alert('删除失败')
    }
  }

  const handleEdit = (kb) => {
    setEditingKB(kb)
    setFormData({
      name: kb.name,
      description: kb.description || '',
      type: kb.type
    })
    setShowModal(true)
  }

  const handleSettings = async (kb) => {
    try {
      const response = await axios.get(`/api/knowledge-bases/${kb.id}/settings`)
      setSettingsKB(kb)
      setSettingsData({
        chat_model: response.data.chat_model,
        embedding_model: response.data.embedding_model,
        system_prompt: response.data.system_prompt,
        temperature: response.data.temperature,
        top_p: response.data.top_p
      })
      setShowSettingsModal(true)
    } catch (error) {
      console.error('获取知识库配置失败:', error)
      alert('获取配置失败')
    }
  }

  const handleSaveSettings = async () => {
    try {
      await axios.put(`/api/knowledge-bases/${settingsKB.id}/settings`, settingsData)
      setShowSettingsModal(false)
      setSettingsKB(null)
      alert('设置已保存')
    } catch (error) {
      console.error('保存设置失败:', error)
      alert('保存失败')
    }
  }

  const openCreateModal = () => {
    setEditingKB(null)
    setFormData({ name: '', description: '', type: 'independent' })
    setShowModal(true)
  }

  if (loading) {
    return <div className="text-center py-8">加载中...</div>
  }

  return (
    <div className="max-w-6xl mx-auto">
      {/* 标题栏 */}
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-2xl font-bold text-gray-800">知识库管理</h2>
        <button
          onClick={openCreateModal}
          className="px-4 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600"
        >
          + 新建知识库
        </button>
      </div>

      {/* 知识库列表 */}
      {knowledgeBases.length === 0 ? (
        <div className="text-center py-16 bg-white rounded-lg border">
          <p className="text-gray-500 mb-4">暂无知识库</p>
          <button
            onClick={openCreateModal}
            className="px-4 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600"
          >
            创建第一个知识库
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {knowledgeBases.map(kb => (
            <div key={kb.id} className="bg-white rounded-lg shadow-sm border p-6">
              <div className="flex justify-between items-start mb-4">
                <div>
                  <h3 className="text-lg font-semibold text-gray-800">{kb.name}</h3>
                  <span className={`inline-block mt-1 px-2 py-1 text-xs rounded ${
                    kb.type === 'independent' ? 'bg-green-100 text-green-700' : 'bg-purple-100 text-purple-700'
                  }`}>
                    {kb.type === 'independent' ? '独立向量库' : '分组'}
                  </span>
                </div>
              </div>
              <p className="text-gray-600 text-sm mb-4">
                {kb.description || '暂无描述'}
              </p>
              <div className="text-xs text-gray-500 mb-4">
                创建时间: {new Date(kb.created_at).toLocaleString()}
              </div>
              <div className="flex gap-2">
                <button
                  onClick={() => handleSettings(kb)}
                  className="flex-1 px-3 py-2 bg-gray-100 text-gray-700 rounded hover:bg-gray-200 text-sm"
                >
                  配置
                </button>
                <button
                  onClick={() => handleEdit(kb)}
                  className="flex-1 px-3 py-2 bg-blue-100 text-blue-700 rounded hover:bg-blue-200 text-sm"
                >
                  编辑
                </button>
                <button
                  onClick={() => handleDelete(kb)}
                  className="flex-1 px-3 py-2 bg-red-100 text-red-700 rounded hover:bg-red-200 text-sm"
                >
                  删除
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* 创建/编辑弹窗 */}
      {showModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 w-full max-w-md">
            <div className="flex justify-between items-center mb-4">
              <h3 className="text-xl font-semibold">
                {editingKB ? '编辑知识库' : '新建知识库'}
              </h3>
              <button onClick={() => setShowModal(false)} className="text-gray-500 hover:text-gray-700">
                ✕
              </button>
            </div>
            <form onSubmit={handleSubmit}>
              <div className="mb-4">
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  名称
                </label>
                <input
                  type="text"
                  value={formData.name}
                  onChange={(e) => setFormData({...formData, name: e.target.value})}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                  required
                />
              </div>
              <div className="mb-4">
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  类型
                </label>
                <div className="flex gap-4">
                  <label className="flex items-center">
                    <input
                      type="radio"
                      name="type"
                      value="independent"
                      checked={formData.type === 'independent'}
                      onChange={(e) => setFormData({...formData, type: e.target.value})}
                      className="mr-2"
                    />
                    独立向量库
                  </label>
                  <label className="flex items-center">
                    <input
                      type="radio"
                      name="type"
                      value="grouped"
                      checked={formData.type === 'grouped'}
                      onChange={(e) => setFormData({...formData, type: e.target.value})}
                      className="mr-2"
                    />
                    分组
                  </label>
                </div>
              </div>
              <div className="mb-4">
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  描述
                </label>
                <textarea
                  value={formData.description}
                  onChange={(e) => setFormData({...formData, description: e.target.value})}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                  rows="3"
                />
              </div>
              <div className="flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50"
                >
                  取消
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600"
                >
                  保存
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* 配置弹窗 */}
      {showSettingsModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 w-full max-w-lg">
            <div className="flex justify-between items-center mb-4">
              <h3 className="text-xl font-semibold">
                知识库配置 - {settingsKB?.name}
              </h3>
              <button onClick={() => setShowSettingsModal(false)} className="text-gray-500 hover:text-gray-700">
                ✕
              </button>
            </div>

            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  聊天模型
                </label>
                <select
                  value={settingsData.chat_model}
                  onChange={(e) => setSettingsData({...settingsData, chat_model: e.target.value})}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                >
                  {availableModels.map(model => (
                    <option key={model} value={model}>{model}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  向量模型
                </label>
                <input
                  type="text"
                  value={settingsData.embedding_model}
                  onChange={(e) => setSettingsData({...settingsData, embedding_model: e.target.value})}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  系统提示词
                </label>
                <textarea
                  value={settingsData.system_prompt}
                  onChange={(e) => setSettingsData({...settingsData, system_prompt: e.target.value})}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                  rows="3"
                  placeholder="你是一个有帮助的AI助手..."
                />
              </div>

              <div>
                <div className="flex justify-between items-center mb-2">
                  <label className="text-sm font-medium text-gray-700">温度 (Temperature)</label>
                  <span className="text-sm text-gray-600">{settingsData.temperature}</span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="2"
                  step="0.1"
                  value={settingsData.temperature}
                  onChange={(e) => setSettingsData({...settingsData, temperature: parseFloat(e.target.value)})}
                  className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer"
                />
              </div>

              <div>
                <div className="flex justify-between items-center mb-2">
                  <label className="text-sm font-medium text-gray-700">Top P</label>
                  <span className="text-sm text-gray-600">{settingsData.top_p}</span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.1"
                  value={settingsData.top_p}
                  onChange={(e) => setSettingsData({...settingsData, top_p: parseFloat(e.target.value)})}
                  className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer"
                />
              </div>
            </div>

            <div className="flex justify-end gap-2 mt-6">
              <button
                onClick={() => setShowSettingsModal(false)}
                className="px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50"
              >
                取消
              </button>
              <button
                onClick={handleSaveSettings}
                className="px-4 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600"
              >
                保存
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default KnowledgeBases