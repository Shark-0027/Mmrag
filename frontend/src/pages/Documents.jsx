import { useState, useEffect } from 'react'
import axios from 'axios'

function Documents() {
  const [documents, setDocuments] = useState([])
  const [knowledgeBases, setKnowledgeBases] = useState([])
  const [tags, setTags] = useState([])
  const [selectedKB, setSelectedKB] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [deleting, setDeleting] = useState(null)
  const [rebuilding, setRebuilding] = useState(null)
  const [message, setMessage] = useState({ type: '', text: '' })
  const [showTagModal, setShowTagModal] = useState(false)
  const [selectedDoc, setSelectedDoc] = useState(null)
  const [docTags, setDocTags] = useState([])
  const [newTagName, setNewTagName] = useState('')

  useEffect(() => {
    fetchKnowledgeBases()
    fetchTags()
  }, [])

  useEffect(() => {
    fetchDocuments()
  }, [selectedKB])

  const fetchKnowledgeBases = async () => {
    try {
      const response = await axios.get('/api/knowledge-bases')
      setKnowledgeBases(response.data)
    } catch (error) {
      console.error('获取知识库列表失败:', error)
    }
  }

  const fetchTags = async () => {
    try {
      const response = await axios.get('/api/tags')
      setTags(response.data)
    } catch (error) {
      console.error('获取标签列表失败:', error)
    }
  }

  const fetchDocuments = async () => {
    try {
      const url = selectedKB ? `/api/documents?kb_id=${selectedKB}` : '/api/documents'
      const response = await axios.get(url)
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
    if (selectedKB) {
      formData.append('kb_id', selectedKB)
    }

    try {
      const response = await axios.post('/api/documents/upload', formData, {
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

  const handleRebuild = async (docId) => {
    if (!confirm('确定要重建此文档的索引吗？')) return

    setRebuilding(docId)
    showMessage('', '')

    try {
      const response = await axios.post(`/api/documents/${docId}/rebuild`)
      showMessage('success', `索引重建成功，共 ${response.data.chunks} 个片段`)
    } catch (error) {
      const errorMsg = error.response?.data?.detail || '索引重建失败'
      showMessage('error', errorMsg)
    } finally {
      setRebuilding(null)
    }
  }

  const openTagModal = async (doc) => {
    setSelectedDoc(doc)
    try {
      const response = await axios.get(`/api/tags/documents/${doc.id}`)
      setDocTags(response.data)
    } catch (error) {
      setDocTags([])
    }
    setShowTagModal(true)
  }

  const handleAddTag = async (tagId) => {
    if (!selectedDoc) return
    try {
      await axios.post(`/api/tags/documents/${selectedDoc.id}/tags/${tagId}`)
      const response = await axios.get(`/api/tags/documents/${selectedDoc.id}`)
      setDocTags(response.data)
    } catch (error) {
      console.error('添加标签失败:', error)
    }
  }

  const handleRemoveTag = async (tagId) => {
    if (!selectedDoc) return
    try {
      await axios.delete(`/api/tags/documents/${selectedDoc.id}/tags/${tagId}`)
      const response = await axios.get(`/api/tags/documents/${selectedDoc.id}`)
      setDocTags(response.data)
    } catch (error) {
      console.error('移除标签失败:', error)
    }
  }

  const handleCreateTag = async (e) => {
    e.preventDefault()
    if (!newTagName.trim()) return
    try {
      await axios.post('/api/tags', { name: newTagName })
      setNewTagName('')
      fetchTags()
    } catch (error) {
      console.error('创建标签失败:', error)
    }
  }

  const handleDeleteTag = async (tagId) => {
    if (!confirm('确定要删除这个标签吗？')) return
    try {
      await axios.delete(`/api/tags/${tagId}`)
      fetchTags()
    } catch (error) {
      console.error('删除标签失败:', error)
    }
  }

  const showMessage = (type, text) => {
    setMessage({ type, text })
    if (type && text) {
      setTimeout(() => setMessage({ type: '', text: '' }), 3000)
    }
  }

  // 检查文档是否已有某个标签
  const hasTag = (tagId) => docTags.some(t => t.id === tagId)

  return (
    <div className="max-w-4xl mx-auto">
      {/* 知识库选择 */}
      <div className="bg-white rounded-lg shadow-sm border p-4 mb-4">
        <div className="flex items-center gap-4">
          <span className="text-sm font-medium text-gray-700">知识库:</span>
          <select
            value={selectedKB || ''}
            onChange={(e) => setSelectedKB(e.target.value ? parseInt(e.target.value) : null)}
            className="px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
          >
            <option value="">全部文档</option>
            {knowledgeBases.map(kb => (
              <option key={kb.id} value={kb.id}>{kb.name}</option>
            ))}
          </select>
        </div>
      </div>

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

      {/* 标签管理 */}
      <div className="bg-white rounded-lg shadow-sm border p-6 mb-6">
        <h2 className="text-lg font-medium mb-4">标签管理</h2>
        <div className="flex flex-wrap gap-2 mb-4">
          {tags.map(tag => (
            <span
              key={tag.id}
              className="inline-flex items-center gap-1 px-3 py-1 rounded-full text-sm"
              style={{ backgroundColor: tag.color + '20', color: tag.color }}
            >
              {tag.name}
              <button
                onClick={() => handleDeleteTag(tag.id)}
                className="hover:opacity-70"
              >
                ×
              </button>
            </span>
          ))}
        </div>
        <form onSubmit={handleCreateTag} className="flex gap-2">
          <input
            type="text"
            value={newTagName}
            onChange={(e) => setNewTagName(e.target.value)}
            placeholder="新标签名称"
            className="flex-1 px-3 py-2 border border-gray-300 rounded-lg text-sm"
          />
          <button
            type="submit"
            className="px-4 py-2 bg-blue-500 text-white rounded-lg text-sm hover:bg-blue-600"
          >
            添加标签
          </button>
        </form>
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
              <li key={doc.id} className="px-6 py-4">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-gray-900">{doc.filename}</p>
                    <p className="text-sm text-gray-500">上传时间：{new Date(doc.created_at).toLocaleString()}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => openTagModal(doc)}
                      className="ml-4 px-3 py-1 text-sm text-blue-600 hover:bg-blue-50 rounded"
                    >
                      标签
                    </button>
                    <button
                      onClick={() => handleRebuild(doc.id)}
                      disabled={rebuilding === doc.id}
                      className="ml-4 px-3 py-1 text-sm text-orange-600 hover:bg-orange-50 rounded disabled:opacity-50"
                    >
                      {rebuilding === doc.id ? '重建中...' : '重建索引'}
                    </button>
                    <button
                      onClick={() => handleDelete(doc.id)}
                      disabled={deleting === doc.id}
                      className="ml-4 px-3 py-1 text-sm text-red-600 hover:bg-red-50 rounded disabled:opacity-50"
                    >
                      {deleting === doc.id ? '删除中...' : '删除'}
                    </button>
                  </div>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* 标签弹窗 */}
      {showTagModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 w-full max-w-md">
            <div className="flex justify-between items-center mb-4">
              <h3 className="text-xl font-semibold">文档标签 - {selectedDoc?.filename}</h3>
              <button onClick={() => setShowTagModal(false)} className="text-gray-500 hover:text-gray-700">
                ✕
              </button>
            </div>
            <div className="mb-4">
              <p className="text-sm text-gray-600 mb-2">当前标签:</p>
              <div className="flex flex-wrap gap-2">
                {docTags.length === 0 ? (
                  <span className="text-sm text-gray-400">暂无标签</span>
                ) : (
                  docTags.map(tag => (
                    <span
                      key={tag.id}
                      className="inline-flex items-center gap-1 px-3 py-1 rounded-full text-sm"
                      style={{ backgroundColor: tag.color + '20', color: tag.color }}
                    >
                      {tag.name}
                      <button onClick={() => handleRemoveTag(tag.id)} className="hover:opacity-70">×</button>
                    </span>
                  ))
                )}
              </div>
            </div>
            <div>
              <p className="text-sm text-gray-600 mb-2">添加标签:</p>
              <div className="flex flex-wrap gap-2">
                {tags.filter(t => !hasTag(t.id)).map(tag => (
                  <button
                    key={tag.id}
                    onClick={() => handleAddTag(tag.id)}
                    className="px-3 py-1 rounded-full text-sm border hover:bg-gray-50"
                    style={{ borderColor: tag.color, color: tag.color }}
                  >
                    + {tag.name}
                  </button>
                ))}
              </div>
            </div>
            <div className="flex justify-end mt-6">
              <button
                onClick={() => setShowTagModal(false)}
                className="px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200"
              >
                关闭
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default Documents