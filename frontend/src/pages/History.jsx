import { useState, useEffect } from 'react'
import axios from 'axios'

function History() {
  const [conversations, setConversations] = useState([])
  const [selectedConv, setSelectedConv] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchHistory()
  }, [])

  const fetchHistory = async () => {
    setLoading(true)
    try {
      const response = await axios.get('/api/history')
      setConversations(response.data)
    } catch (error) {
      console.error('获取历史记录失败:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleSelect = async (convId) => {
    try {
      const response = await axios.get(`/api/history/${convId}`)
      setSelectedConv(response.data)
    } catch (error) {
      console.error('获取对话详情失败:', error)
    }
  }

  return (
    <div className="max-w-4xl mx-auto">
      <div className="bg-white rounded-lg shadow-sm border">
        <div className="px-6 py-4 border-b">
          <h2 className="text-lg font-medium">对话历史</h2>
        </div>

        {loading ? (
          <div className="p-8 text-center text-gray-500">加载中...</div>
        ) : conversations.length === 0 ? (
          <div className="p-8 text-center text-gray-500">
            暂无对话历史
          </div>
        ) : (
          <div className="divide-y divide-gray-200">
            {conversations.map(conv => (
              <div
                key={conv.id}
                onClick={() => handleSelect(conv.id)}
                className={`px-6 py-4 cursor-pointer hover:bg-gray-50 ${
                  selectedConv?.id === conv.id ? 'bg-blue-50' : ''
                }`}
              >
                <div className="flex justify-between items-start">
                  <div className="flex-1">
                    <p className="text-sm font-medium text-gray-900 truncate">
                      {conv.question}
                    </p>
                    {conv.document_filename && (
                      <p className="text-xs text-gray-500 mt-1">
                        文档：{conv.document_filename}
                      </p>
                    )}
                    <p className="text-xs text-gray-400 mt-1">
                      {conv.created_at}
                    </p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* 对话详情弹窗 */}
      {selectedConv && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-lg max-w-2xl w-full max-h-[80vh] overflow-y-auto">
            <div className="px-6 py-4 border-b flex justify-between items-center sticky top-0 bg-white">
              <h3 className="text-lg font-medium">对话详情</h3>
              <button
                onClick={() => setSelectedConv(null)}
                className="text-gray-400 hover:text-gray-600"
              >
                ✕
              </button>
            </div>
            <div className="p-6 space-y-4">
              <div>
                <h4 className="text-sm font-medium text-gray-500 mb-2">问题</h4>
                <div className="bg-gray-50 rounded-lg p-4 text-gray-800">
                  {selectedConv.question}
                </div>
              </div>
              <div>
                <h4 className="text-sm font-medium text-gray-500 mb-2">回答</h4>
                <div className="bg-blue-50 rounded-lg p-4 text-gray-800 whitespace-pre-wrap">
                  {selectedConv.answer || '暂无回答'}
                </div>
              </div>
              <div className="text-sm text-gray-500">
                时间：{selectedConv.created_at}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default History