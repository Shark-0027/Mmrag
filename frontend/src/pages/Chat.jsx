import { useState, useEffect, useRef } from 'react'
import axios from 'axios'

function Chat() {
  const [documents, setDocuments] = useState([])
  const [selectedDoc, setSelectedDoc] = useState('')
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState([])
  const [loading, setLoading] = useState(false)
  const messagesEndRef = useRef(null)

  // 加载文档列表
  useEffect(() => {
    fetchDocuments()
  }, [])

  // 自动滚动到底部
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const fetchDocuments = async () => {
    try {
      const response = await axios.get('/api/documents')
      setDocuments(response.data)
      if (response.data.length > 0) {
        setSelectedDoc(response.data[0].id.toString())
      }
    } catch (error) {
      console.error('获取文档列表失败:', error)
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()

    if (!selectedDoc || !question.trim()) {
      return
    }

    const userMessage = { role: 'user', content: question }
    setMessages(prev => [...prev, userMessage])
    setQuestion('')
    setLoading(true)

    try {
      const response = await axios.post('/api/chat/stream', {
        doc_id: parseInt(selectedDoc),
        question: question
      }, {
        responseType: 'blob'
      })

      const reader = response.data.stream().getReader()
      const decoder = new TextDecoder()
      let assistantMessage = ''

      setMessages(prev => [...prev, { role: 'assistant', content: '' }])

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        const chunk = decoder.decode(value)
        const lines = chunk.split('\n')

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
      }
    } catch (error) {
      console.error('提问失败:', error)
      setMessages(prev => [...prev, { role: 'assistant', content: '抱歉，出现了一些问题，请稍后重试。' }])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-4xl mx-auto">
      {/* 文档选择 */}
      <div className="mb-6">
        <label className="block text-sm font-medium text-gray-700 mb-2">
          选择文档
        </label>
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
      </div>

      {/* 聊天记录 */}
      <div className="bg-white rounded-lg shadow-sm border mb-6 h-96 overflow-y-auto">
        <div className="p-4 space-y-4">
          {messages.length === 0 ? (
            <div className="text-center text-gray-500 py-16">
              <p>请选择文档并输入问题开始问答</p>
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

      {/* 输入框 */}
      <form onSubmit={handleSubmit} className="flex gap-4">
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="请输入您的问题..."
          className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
          disabled={loading || documents.length === 0}
        />
        <button
          type="submit"
          disabled={loading || !selectedDoc || !question.trim()}
          className="px-6 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600 disabled:bg-gray-300 disabled:cursor-not-allowed"
        >
          {loading ? '回答中...' : '发送'}
        </button>
      </form>
    </div>
  )
}

export default Chat