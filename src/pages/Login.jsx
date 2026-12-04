import { useState } from 'react'
import { Field } from '../components/ui'
export default function Login() {
  const [mode, setMode] = useState('login')
  const [show, setShow] = useState(false)
  const [errors, setErrors] = useState({})
  const [msg, setMsg] = useState('')
  const reg = mode === 'register'
  const submit = (e) => {
    e.preventDefault()
    const d = Object.fromEntries(new FormData(e.currentTarget)), x = {}
    if (reg && !d.name.trim()) x.name = 'Enter your name.'
    if (!/^\S+@\S+\.\S+$/.test(d.email)) x.email = 'Enter a valid email address.'
    if (d.password.length < 8) x.password = 'Use at least 8 characters.'
    setErrors(x)
    setMsg(Object.keys(x).length ? '' : 'The form is valid. Authentication is not connected yet, so no account was created or signed in.')
  }
  return (
    <section className="page wrap auth">
      <h1>{reg ? 'Create your account' : 'Welcome back'}</h1>
      <form onSubmit={submit} noValidate key={mode}>
        {reg && <Field id="name" label="Full name" autoComplete="name" error={errors.name} />}
        <Field id="email" label="Email" type="email" autoComplete="email" error={errors.email} />
        <Field id="password" label="Password" type={show ? 'text' : 'password'} autoComplete={reg ? 'new-password' : 'current-password'} error={errors.password} />
        <button type="button" className="link" aria-pressed={show} onClick={() => setShow(!show)}>{show ? 'Hide password' : 'Show password'}</button>
        <button className="btn primary lg">{reg ? 'Register' : 'Login'}</button>
        <p role="status">{msg}</p>
      </form>
      <button className="link" onClick={() => { setMode(reg ? 'login' : 'register'); setErrors({}); setMsg('') }}>{reg ? 'Have an account? Login' : 'New here? Create an account'}</button>
    </section>
  )
}
