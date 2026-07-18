import { useNavigate } from 'react-router-dom'
import { Button } from '../../components/Button/Button'
import styles from './Home.module.css'

export function Home() {
  const navigate = useNavigate()

  return (
    <section className={styles.hero}>
      <h1 className={styles.title}>Welcome to E-Learning</h1>
      <p className={styles.subtitle}>
        Learn at your own pace with a curriculum built around real practice.
      </p>
      <div className={styles.actions}>
        <Button variant="primary" onClick={() => navigate('/exams')}>
          Get started
        </Button>
        <Button variant="secondary" onClick={() => navigate('/exams')}>
          Browse exams
        </Button>
      </div>
    </section>
  )
}
