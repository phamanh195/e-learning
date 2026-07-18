import { useState } from 'react'
import type { FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { Button } from '../../components/Button/Button'
import { TextInput } from '../../components/TextInput/TextInput'
import { login } from '../../lib/auth'
import styles from './Login.module.css'

interface FieldErrors {
  email?: string
  password?: string
}

export function Login() {
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({})
  const [formError, setFormError] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFormError('')

    const errors: FieldErrors = {}
    if (!email.trim()) errors.email = 'Email is required'
    if (!password) errors.password = 'Password is required'
    setFieldErrors(errors)
    if (errors.email || errors.password) return

    setIsSubmitting(true)
    try {
      await login({ email, password })
      navigate('/exams')
    } catch {
      setFormError('Invalid email or password')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <section className={styles.container}>
      <form className={styles.card} onSubmit={handleSubmit} noValidate>
        <h1 className={styles.title}>Login</h1>

        <TextInput
          label="Email"
          type="email"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          error={fieldErrors.email}
          autoComplete="email"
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
