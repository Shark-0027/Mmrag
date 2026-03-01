import { Routes, Route, Link, useLocation } from 'react-router-dom'
import Chat from './pages/Chat'
import Documents from './pages/Documents'
import History from './pages/History'
import Settings from './components/Settings'
import KnowledgeBases from './pages/KnowledgeBases'
import { useState } from 'react'

function App() {
  const location = useLocation()
  const [settingsOpen, setSettingsOpen] = useState(false)
  const [settingsKey, setSettingsKey] = useState(0)

  const isActive = (path) => {
    return location.pathname === path ? 'border-blue-500 text-blue-600' : 'border-transparent text-gray-600 hover:text-gray-900'
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* 导航栏 */}
      <nav className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between h-16">
            <div className="flex items-center">
              <h1 className="text-xl font-bold text-gray-800">RAG 知识库</h1>
            </div>
            <div className="flex space-x-8">
              <Link
                to="/"
                className={`inline-flex items-center px-1 pt-1 border-b-2 text-sm font-medium ${isActive('/')}`}
              >
                问答
              </Link>
              <Link
                to="/knowledge-bases"
                className={`inline-flex items-center px-1 pt-1 border-b-2 text-sm font-medium ${isActive('/knowledge-bases')}`}
              >
                知识库
              </Link>
              <Link
                to="/documents"
                className={`inline-flex items-center px-1 pt-1 border-b-2 text-sm font-medium ${isActive('/documents')}`}
              >
                文档管理
              </Link>
              <Link
                to="/history"
                className={`inline-flex items-center px-1 pt-1 border-b-2 text-sm font-medium ${isActive('/history')}`}
              >
                历史记录
              </Link>
              <button
                onClick={() => setSettingsOpen(true)}
                className="inline-flex items-center px-1 pt-1 border-b-2 border-transparent text-sm font-medium text-gray-600 hover:text-gray-900 hover:border-gray-300"
              >
                设置
              </button>
            </div>
          </div>
        </div>
      </nav>

      {/* 主内容区域 */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <Routes>
          <Route path="/" element={<Chat key={settingsKey} />} />
          <Route path="/knowledge-bases" element={<KnowledgeBases />} />
          <Route path="/documents" element={<Documents />} />
          <Route path="/history" element={<History />} />
        </Routes>
      </main>

      {/* 设置弹窗 */}
      <Settings isOpen={settingsOpen} onClose={() => setSettingsOpen(false)} onSave={() => setSettingsKey(k => k + 1)} />
    </div>
  )
}

export default App