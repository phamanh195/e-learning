import { Route, Routes } from 'react-router-dom'
import { AppFrame } from './components/AppFrame/AppFrame'
import { Home } from './pages/Home/Home'
import { Login } from './pages/Login/Login'
import { ExamList } from './pages/ExamList/ExamList'
import { AttemptHistory } from './pages/AttemptHistory/AttemptHistory'
import { ExamTaking } from './pages/ExamTaking/ExamTaking'

export function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/login" element={<Login />} />
      <Route element={<AppFrame />}>
        <Route path="/exams" element={<ExamList />} />
        <Route path="/exams/:examCode/take" element={<ExamTaking />} />
        <Route path="/attempt-history" element={<AttemptHistory />} />
        <Route path="/attempts/:attemptId" element={<ExamTaking />} />
      </Route>
    </Routes>
  )
}
