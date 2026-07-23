import { useState } from 'react'
import type { FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { Button } from '../../components/Button/Button'
import { TextInput } from '../../components/TextInput/TextInput'
import { ApiError } from '../../lib/api'
import { login } from '../../lib/auth'
import { useDocumentTitle } from '../../lib/pageTitle'
import styles from './Login.module.css'

interface FieldErrors {
  username?: string
  password?: string
}

export function Login() {
  useDocumentTitle('Login')
  const navigate = useNavigate()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({})
  const [formError, setFormError] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFormError('')

    const errors: FieldErrors = {}
    if (!username.trim()) errors.username = 'Username is required'
    if (!password) errors.password = 'Password is required'
    setFieldErrors(errors)
    if (errors.username || errors.password) return

    setIsSubmitting(true)
    try {
      await login({ username, password })
      navigate('/exams')
    } catch (error) {
      setFormError(error instanceof ApiError ? error.message : 'Invalid username or password')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <section className={styles.container}>
      <form className={styles.card} onSubmit={handleSubmit} noValidate>
        <h1 className={styles.title}>Login</h1>

        <TextInput
          label="Username"
          type="text"
          value={username}
          onChange={(event) => setUsername(event.target.value)}
          error={fieldErrors.username}
          autoComplete="username"
        />

        <TextInput
          label="Password"
          type="password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          error={fieldErrors.password}
          autoComplete="current-password"
        />

        {formError && <p className={styles.formError}>{formError}</p>}

        <Button type="submit" variant="primary" disabled={isSubmitting} className={styles.submit}>
          {isSubmitting ? 'Logging in…' : 'Login'}
        </Button>
      </form>
    </section>
  )
}
