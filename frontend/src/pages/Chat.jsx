import { useState, useEffect, useRef } from 'react'
import axios from 'axios'

function Chat() {
  const [documents, setDocuments] = useState([])
  const [knowledgeBases, setKnowledgeBases] = useState([])
  const [selectedDoc, setSelectedDoc] = useState('')
  const [selectedKB, setSelectedKB] = useState('')
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState([])
  const [loading, setLoading] = useState(false)
  const [availableModels, setAvailableModels] = useState([])
  const [selectedModel, setSelectedModel] = useState('')
  const [temperature, setTemperature] = useState(0.7)
  const [topP, setTopP] = useState(0.9)
  const [chatMode, setChatMode] = useState('doc') // 'doc' or 'kb'
  const messagesEndRef = useRef(null)

  // 加载数据
  useEffect(() => {
    fetchKnowledgeBases()
    fetchDocuments()
    fetchSettings()
  }, [])

  // 自动滚动到底部
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const fetchKnowledgeBases = async () => {
    try {
      const response = await axios.get('/api/knowledge-bases')
      setKnowledgeBases(response.data)
    } catch (error) {
      console.error('获取知识库列表失败:', error)
    }
  }

  const fetchDocuments = async () => {
    try {
      const response = await axios.get('/api/documents')
      setDocuments(response.data)
    } catch (error) {
      console.error('获取文档列表失败:', error)
    }
  }

  const fetchSettings = async () => {
    try {
      const response = await axios.get('/api/settings')
      // 设置可用模型列表
      if (response.data.models && response.data.models.length > 0) {
        setAvailableModels(response.data.models)
        setSelectedModel(response.data.models[0])
      } else {
        // 兼容旧版本：如果没有 models 字段，使用 chat_model
        setAvailableModels([response.data.chat_model])
        setSelectedModel(response.data.chat_model)
      }
      // 加载温度和 top_p 设置
      if (response.data.temperature !== undefined) {
        setTemperature(response.data.temperature)
      }
      if (response.data.top_p !== undefined) {
        setTopP(response.data.top_p)
      }
    } catch (error) {
      console.error('获取设置失败:', error)
    }
  }

  const handleApplySettings = async () => {
    try {
      await axios.post('/api/settings', {
        temperature: temperature,
        top_p: topP
      })
      alert('设置已应用')
    } catch (error) {
      console.error('保存设置失败:', error)
      alert('保存设置失败')
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()

    if (!question.trim()) return
    if (chatMode === 'doc' && !selectedDoc) {
      alert('请选择文档')
      return
    }
    if (chatMode === 'kb' && !selectedKB) {
      alert('请选择知识库')
      return
    }

    const userMessage = { role: 'user', content: question }
    setMessages(prev => [...prev, userMessage])
    setQuestion('')
    setLoading(true)

    try {
      const requestData = {
        question: question,
        model: selectedModel
      }

      if (chatMode === 'doc') {
        requestData.doc_id = parseInt(selectedDoc)
      } else {
        requestData.kb_id = parseInt(selectedKB)
      }

      const response = await axios.post('/api/chat/stream', requestData, {
        responseType: 'text'
      })

      // 使用 text 模式解析 SSE 数据
      const text = response.data
      const lines = text.split('\n')
      let assistantMessage = ''

      setMessages(prev => [...prev, { role: 'assistant', content: '' }])

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          const data = line.slice(6)
          if (data === '[DONE]') continue
          if (data.startsWith('[ERROR]')) {
            console.error('Error:', data)
            continue
          }
          assistantMessage += data
          setMessages(prev => {
            const newMessages = [...prev]
            newMessages[newMessages.length - 1].content = assistantMessage
            return newMessages
          })
        }
      }
    } catch (error) {
      console.error('提问失败:', error)
      const errorMsg = error.response?.data?.detail || '抱歉，出现了一些问题，请稍后重试。'
      setMessages(prev => [...prev, { role: 'assistant', content: errorMsg }])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-4xl mx-auto">
      {/* 聊天模式选择 */}
      <div className="bg-white rounded-lg shadow-sm border p-4 mb-4">
        <div className="flex items-center gap-4">
          <span className="text-sm font-medium text-gray-700">聊天模式:</span>
          <div className="flex gap-4">
            <label className="flex items-center">
              <input
                type="radio"
                name="chatMode"
                value="doc"
                checked={chatMode === 'doc'}
                onChange={(e) => setChatMode(e.target.value)}
                className="mr-2"
              />
              按文档聊天
            </label>
            <label className="flex items-center">
              <input
                type="radio"
                name="chatMode"
                value="kb"
                checked={chatMode === 'kb'}
                onChange={(e) => setChatMode(e.target.value)}
                className="mr-2"
              />
              按知识库聊天
            </label>
          </div>
        </div>
      </div>

      {/* 文档/知识库选择 */}
      <div className="mb-6">
        <label className="block text-sm font-medium text-gray-700 mb-2">
          {chatMode === 'doc' ? '选择文档' : '选择知识库'}
        </label>
        {chatMode === 'doc' ? (
          <select
            value={selectedDoc}
            onChange={(e) => setSelectedDoc(e.target.value)}
            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
          >
            {documents.length === 0 ? (
              <option value="">暂无文档，请先上传文档</option>
            ) : (
              documents.map(doc => (
                <option key={doc.id} value={doc.id}>
                  {doc.filename}
                </option>
              ))
            )}
          </select>
        ) : (
          <select
            value={selectedKB}
            onChange={(e) => setSelectedKB(e.target.value)}
            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
          >
            {knowledgeBases.length === 0 ? (
              <option value="">暂无知识库，请先创建知识库</option>
            ) : (
              knowledgeBases.map(kb => (
                <option key={kb.id} value={kb.id}>
                  {kb.name} ({kb.type === 'independent' ? '独立向量库' : '分组'})
                </option>
              ))
            )}
          </select>
        )}
      </div>

      {/* 聊天记录 */}
      <div className="bg-white rounded-lg shadow-sm border mb-6 h-96 overflow-y-auto">
        <div className="p-4 space-y-4">
          {messages.length === 0 ? (
            <div className="text-center text-gray-500 py-16">
              <p>请选择{chatMode === 'doc' ? '文档' : '知识库'}并输入问题开始问答</p>
            </div>
          ) : (
            messages.map((msg, index) => (
              <div key={index} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div className={`max-w-[70%] rounded-lg px-4 py-2 ${
                  msg.role === 'user'
                    ? 'bg-blue-500 text-white'
                    : 'bg-gray-100 text-gray-800 whitespace-pre-wrap'
                }`}>
                  {msg.content}
                </div>
              </div>
            ))
          )}
          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* 生成参数设置 */}
      <div className="bg-white rounded-lg shadow-sm border mb-4 p-4">
        <div className="grid grid-cols-2 gap-6">
          {/* 温度滑动条 */}
          <div>
            <div className="flex justify-between items-center mb-2">
              <label className="text-sm font-medium text-gray-700">温度 (Temperature)</label>
              <span className="text-sm text-gray-600">{temperature}</span>
            </div>
            <input
              type="range"
              min="0"
              max="2"
              step="0.1"
              value={temperature}
              onChange={(e) => setTemperature(parseFloat(e.target.value))}
              className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer"
            />
            <div className="flex justify-between text-xs text-gray-500 mt-1">
              <span>精确</span>
              <span>随机</span>
            </div>
          </div>

          {/* Top_p 滑动条 */}
          <div>
            <div className="flex justify-between items-center mb-2">
              <label className="text-sm font-medium text-gray-700">Top P</label>
              <span className="text-sm text-gray-600">{topP}</span>
            </div>
            <input
              type="range"
              min="0"
              max="1"
              step="0.1"
              value={topP}
              onChange={(e) => setTopP(parseFloat(e.target.value))}
              className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer"
            />
            <div className="flex justify-between text-xs text-gray-500 mt-1">
              <span>集中</span>
              <span>多样</span>
            </div>
          </div>
        </div>

        {/* 应用按钮 */}
        <div className="mt-4 flex justify-end">
          <button
            onClick={handleApplySettings}
            className="px-4 py-2 bg-green-500 text-white rounded-lg hover:bg-green-600 text-sm"
          >
            应用
          </button>
        </div>
      </div>

      {/* 输入框 */}
      <form onSubmit={handleSubmit} className="flex gap-4 items-center">
        {/* 模型选择 */}
        <select
          value={selectedModel}
          onChange={(e) => setSelectedModel(e.target.value)}
          className="px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-sm"
          disabled={loading}
        >
          {availableModels.map(model => (
            <option key={model} value={model}>
              {model}
            </option>
          ))}
        </select>
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="请输入您的问题..."
          className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
          disabled={loading}
        />
        <button
          type="submit"
          disabled={loading || (chatMode === 'doc' ? !selectedDoc : !selectedKB) || !question.trim()}
          className="px-6 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600 disabled:bg-gray-300 disabled:cursor-not-allowed"
        >
          {loading ? '回答中...' : '发送'}
        </button>
      </form>
    </div>
  )
}

export default Chat