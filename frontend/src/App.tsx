import { useEffect, useState } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import { AppFrame } from './components/AppFrame/AppFrame'
import { Login } from './pages/Login/Login'
import { ExamList } from './pages/ExamList/ExamList'
import { AttemptHistory } from './pages/AttemptHistory/AttemptHistory'
import { ExamTaking } from './pages/ExamTaking/ExamTaking'
import { isAuthenticated, restoreSession } from './lib/auth'

function RequireAuth({ children }: { children: React.ReactElement }) {
  const [checking, setChecking] = useState(!isAuthenticated())

  useEffect(() => {
    if (!checking) return
    restoreSession().finally(() => setChecking(false))
  }, [checking])

  if (checking) return null
  if (!isAuthenticated()) return <Navigate to="/login" replace />
  return children
}

export function App() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/exams" replace />} />
      <Route path="/login" element={<Login />} />
      <Route
        element={
          <RequireAuth>
            <AppFrame />
          </RequireAuth>
        }
      >
        <Route path="/exams" element={<ExamList />} />
        <Route path="/exams/:examCode/take" element={<ExamTaking />} />
        <Route path="/attempt-history" element={<AttemptHistory />} />
        <Route path="/attempts/:attemptId" element={<ExamTaking />} />
      </Route>
    </Routes>
  )
}
