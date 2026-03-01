import { useState, useEffect } from 'react'
import axios from 'axios'

function Documents() {
  const [documents, setDocuments] = useState([])
  const [uploading, setUploading] = useState(false)
  const [deleting, setDeleting] = useState(null)
  const [message, setMessage] = useState({ type: '', text: '' })

  useEffect(() => {
    fetchDocuments()
  }, [])

  const fetchDocuments = async () => {
    try {
      const response = await axios.get('/api/documents')
      setDocuments(response.data)
    } catch (error) {
      console.error('获取文档列表失败:', error)
      showMessage('error', '获取文档列表失败')
    }
  }

  const handleUpload = async (e) => {
    const file = e.target.files[0]
    if (!file) return

    setUploading(true)
    showMessage('', '')

    const formData = new FormData()
    formData.append('file', file)

    try {
      const response = await axios.post('/api/upload', formData, {
        headers: {
          'Content-Type': 'multipart/form-data'
        }
      })
      showMessage('success', `上传成功：${file.name}，已切分为 ${response.data.chunks} 个片段`)
      fetchDocuments()
    } catch (error) {
      const errorMsg = error.response?.data?.detail || '上传失败'
      showMessage('error', errorMsg)
    } finally {
      setUploading(false)
      e.target.value = '' // 重置文件输入
    }
  }

  const handleDelete = async (docId) => {
    if (!confirm('确定要删除这个文档吗？')) return

    setDeleting(docId)
    showMessage('', '')

    try {
      await axios.delete(`/api/documents/${docId}`)
      showMessage('success', '删除成功')
      fetchDocuments()
    } catch (error) {
      showMessage('error', '删除失败')
    } finally {
      setDeleting(null)
    }
  }

  const showMessage = (type, text) => {
    setMessage({ type, text })
    if (type && text) {
      setTimeout(() => setMessage({ type: '', text: '' }), 3000)
    }
  }

  return (
    <div className="max-w-4xl mx-auto">
      {/* 上传区域 */}
      <div className="bg-white rounded-lg shadow-sm border p-6 mb-6">
        <h2 className="text-lg font-medium mb-4">上传文档</h2>
        <label className="flex flex-col items-center justify-center w-full h-32 border-2 border-dashed border-gray-300 rounded-lg cursor-pointer hover:bg-gray-50">
          <div className="flex flex-col items-center justify-center pt-5 pb-6">
            <svg className="w-8 h-8 mb-4 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
            </svg>
            <p className="text-sm text-gray-500">
              {uploading ? '上传中...' : '点击或拖拽文件到此区域上传'}
            </p>
            <p className="text-xs text-gray-400 mt-1">支持 PDF、TXT、DOCX、MD 格式</p>
          </div>
          <input
            type="file"
            accept=".pdf,.txt,.docx,.md"
            onChange={handleUpload}
            disabled={uploading}
            className="hidden"
          />
        </label>

        {/* 消息提示 */}
        {message.text && (
          <div className={`mt-4 p-3 rounded-lg ${
            message.type === 'success' ? 'bg-green-50 text-green-700' : 'bg-red-50 text-red-700'
          }`}>
            {message.text}
          </div>
        )}
      </div>

      {/* 文档列表 */}
      <div className="bg-white rounded-lg shadow-sm border">
        <div className="px-6 py-4 border-b">
          <h2 className="text-lg font-medium">文档列表</h2>
        </div>

        {documents.length === 0 ? (
          <div className="p-8 text-center text-gray-500">
            暂无上传的文档
          </div>
        ) : (
          <ul className="divide-y divide-gray-200">
            {documents.map(doc => (
              <li key={doc.id} className="px-6 py-4 flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-900">{doc.filename}</p>
                  <p className="text-sm text-gray-500">上传时间：{doc.created_at}</p>
                </div>
                <button
                  onClick={() => handleDelete(doc.id)}
                  disabled={deleting === doc.id}
                  className="ml-4 px-3 py-1 text-sm text-red-600 hover:bg-red-50 rounded disabled:opacity-50"
                >
                  {deleting === doc.id ? '删除中...' : '删除'}
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}

export default Documents