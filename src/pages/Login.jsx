import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Field } from '../components/ui'
import { useAuth } from '../lib/authContext'

const EMPLOYMENT_TYPES = ['Salaried', 'Self-employed', 'Student', 'Business Owner', 'Other']
const MIN_SIGNUP_AGE = 18

function isAtLeastMinAge(value) {
  const dob = new Date(`${value}T00:00:00`)
  if (Number.isNaN(dob.getTime())) return false
  const now = new Date()
  const cutoff = new Date(
    now.getFullYear() - MIN_SIGNUP_AGE,
    now.getMonth(),
    now.getDate(),
  )
  return dob <= cutoff
}

const EMPTY = {
  full_name: '',
  email: '',
  phone_number: '',
  city: '',
  employment_type: '',
  pan_number: '',
  date_of_birth: '',
  employer_name: '',
  year_in_college: '',
  password: '',
  confirm_password: '',
}

function validate(mode, d) {
  const errors = {}
  if (!/^\S+@\S+\.\S+$/.test(d.email.trim())) errors.email = 'Enter a valid email address.'

  if (mode === 'register') {
    if (!d.full_name.trim()) errors.full_name = 'Enter your full name.'
    if (!d.phone_number.trim()) errors.phone_number = 'Enter your mobile number.'
    else if (!/^[6-9]\d{9}$/.test(d.phone_number.trim()))
      errors.phone_number = 'Enter a valid 10-digit mobile number.'
    if (!d.city.trim()) errors.city = 'Enter your city.'
    if (!d.employment_type) errors.employment_type = 'Select an employment type.'
    if (!d.pan_number.trim()) errors.pan_number = 'Enter your PAN number.'
    else if (!/^[A-Z]{5}[0-9]{4}[A-Z]$/i.test(d.pan_number.trim()))
      errors.pan_number = 'PAN must look like ABCDE1234F.'
    if (!d.date_of_birth) errors.date_of_birth = 'Enter your date of birth.'
    else {
      const dob = new Date(`${d.date_of_birth}T00:00:00`)
      if (Number.isNaN(dob.getTime()) || dob > new Date())
        errors.date_of_birth = 'Enter a valid date of birth in the past.'
      else if (!isAtLeastMinAge(d.date_of_birth))
        errors.date_of_birth = 'You must be at least 18 years old to register.'
    }
    if (!d.employer_name.trim())
      errors.employer_name =
        d.employment_type === 'Student' ? 'Enter your college / institution.' : 'Enter your employer name.'
    if (d.password.length < 8) errors.password = 'Use at least 8 characters.'
    else if (!/[A-Z]/.test(d.password)) errors.password = 'Include at least one uppercase letter.'
    else if (!/[a-z]/.test(d.password)) errors.password = 'Include at least one lowercase letter.'
    else if (!/\d/.test(d.password)) errors.password = 'Include at least one digit.'
    else if (!/[^A-Za-z0-9\s]/.test(d.password)) errors.password = 'Include at least one special character.'
    if (d.confirm_password !== d.password) errors.confirm_password = 'Passwords do not match.'
  } else if (!d.password) {
    errors.password = 'Enter your password.'
  }

  return errors
}

function fieldErrorsFrom(error) {
  const out = {}
  const details = error?.details
  if (details && typeof details === 'object') {
    for (const [key, value] of Object.entries(details)) {
      out[key] = Array.isArray(value) ? value.join(' ') : String(value)
    }
  }
  return out
}

export default function Login() {
  const { user, initializing, login, register, updateProfile, logout } = useAuth()
  const navigate = useNavigate()
  const [mode, setMode] = useState('login')
  const [show, setShow] = useState(false)
  const [data, setData] = useState(EMPTY)
  const [errors, setErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [busy, setBusy] = useState(false)
  const [editingProfile, setEditingProfile] = useState(false)
  const [profileForm, setProfileForm] = useState({ full_name: '', phone_number: '' })
  const [profileMsg, setProfileMsg] = useState('')
  const reg = mode === 'register'

  const set = (e) => setData((d) => ({ ...d, [e.target.name]: e.target.value }))

  if (initializing) {
    return (
      <section className="page wrap auth">
        <h1>Account</h1>
        <p role="status">Checking your session...</p>
      </section>
    )
  }

  if (user) {
    const startProfileEdit = () => {
      setProfileMsg('')
      setErrors({})
      setFormError('')
      setProfileForm({
        full_name: user.full_name || '',
        phone_number: (user.phone_number || '').replace(/^\+91/, ''),
      })
      setEditingProfile(true)
    }

    const saveProfile = async (e) => {
      e.preventDefault()
      setFormError('')
      setProfileMsg('')
      const found = {}
      if (!profileForm.full_name.trim() || profileForm.full_name.trim().length < 2) {
        found.full_name = 'Enter your full name (at least 2 characters).'
      }
      if (!/^(?:\+91)?[6-9]\d{9}$/.test(profileForm.phone_number.trim())) {
        found.phone_number = 'Enter a valid 10-digit Indian mobile number.'
      }
      setErrors(found)
      if (Object.keys(found).length) return

      setBusy(true)
      try {
        await updateProfile({
          full_name: profileForm.full_name.trim(),
          phone_number: profileForm.phone_number.trim(),
        })
        setEditingProfile(false)
        setProfileMsg('Profile updated in database.')
      } catch (err) {
        const fieldErrors = fieldErrorsFrom(err)
        if (Object.keys(fieldErrors).length) setErrors(fieldErrors)
        else setFormError(err?.message || 'Could not update profile.')
      } finally {
        setBusy(false)
      }
    }

    return (
      <section className="page wrap auth">
        <h1>You are signed in</h1>
        <p role="status">
          Signed in as <strong>{user.full_name}</strong> ({user.email}).
        </p>
        {profileMsg && <p role="status">{profileMsg}</p>}
        {!editingProfile ? (
          <>
            <dl className="review">
              <div><dt>Phone</dt><dd>{user.phone_number}</dd></div>
              {user.birth_or_incorporation_date && (
                <div><dt>Date of birth</dt><dd>{user.birth_or_incorporation_date}</dd></div>
              )}
              {user.income_profile && (
                <>
                  <div><dt>Latest employment</dt><dd>{user.income_profile.employment_type}</dd></div>
                  {user.income_profile.employer_name && (
                    <div><dt>Employer</dt><dd>{user.income_profile.employer_name}</dd></div>
                  )}
                </>
              )}
              {user.created_at && (
                <div><dt>Member since</dt><dd>{new Date(user.created_at).toLocaleDateString('en-IN', { dateStyle: 'medium' })}</dd></div>
              )}
            </dl>
            <div className="cta">
              <Link className="btn primary" to="/apply">Start an application</Link>
              <Link className="btn ghost" to="/track">Track applications</Link>
              <button type="button" className="btn ghost" onClick={startProfileEdit}>Edit profile</button>
              <button
                type="button"
                className="btn ghost"
                onClick={async () => {
                  await logout()
                  navigate('/')
                }}
              >
                Log out
              </button>
            </div>
          </>
        ) : (
          <form onSubmit={saveProfile} noValidate>
            <Field
              id="profile_full_name"
              name="full_name"
              label="Full name"
              value={profileForm.full_name}
              onChange={(e) => setProfileForm((p) => ({ ...p, full_name: e.target.value }))}
              error={errors.full_name}
            />
            <Field
              id="profile_phone_number"
              name="phone_number"
              label="10-digit mobile number"
              type="tel"
              value={profileForm.phone_number}
              onChange={(e) => setProfileForm((p) => ({ ...p, phone_number: e.target.value }))}
              error={errors.phone_number}
            />
            {formError && <p className="error" role="alert">{formError}</p>}
            <div className="cta">
              <button type="submit" className="btn primary" disabled={busy}>
                {busy ? 'Saving...' : 'Save changes'}
              </button>
              <button
                type="button"
                className="btn ghost"
                onClick={() => {
                  setEditingProfile(false)
                  setErrors({})
                  setFormError('')
                }}
              >
                Cancel
              </button>
            </div>
          </form>
        )}
      </section>
    )
  }

  const submit = async (e) => {
    e.preventDefault()
    setFormError('')
    const found = validate(mode, data)
    setErrors(found)
    if (Object.keys(found).length) {
      const first = Object.keys(found)[0]
      setTimeout(() => document.getElementById(first)?.focus())
      return
    }

    setBusy(true)
    try {
      if (reg) {
        await register({
          full_name: data.full_name.trim(),
          email: data.email.trim(),
          phone_number: data.phone_number.trim(),
          city: data.city.trim(),
          employment_type: data.employment_type,
          pan_number: data.pan_number.trim().toUpperCase(),
          date_of_birth: data.date_of_birth,
          employer_name: data.employer_name.trim(),
          year_in_college: data.employment_type === 'Student' ? data.year_in_college.trim() || null : null,
          password: data.password,
          confirm_password: data.confirm_password,
        })
      } else {
        await login({ email: data.email.trim(), password: data.password })
      }
    } catch (err) {
      const fieldErrors = fieldErrorsFrom(err)
      if (Object.keys(fieldErrors).length) setErrors(fieldErrors)
      else setFormError(err?.message || 'Something went wrong. Please try again.')
    } finally {
      setBusy(false)
    }
  }

  const switchMode = () => {
    setMode(reg ? 'login' : 'register')
    setErrors({})
    setFormError('')
    setData(EMPTY)
  }

  return (
    <section className="page wrap auth">
      <h1>{reg ? 'Create your account' : 'Welcome back'}</h1>
      <form onSubmit={submit} noValidate key={mode}>
        {reg && (
          <>
            <Field id="full_name" label="Full name" autoComplete="name" value={data.full_name} onChange={set} error={errors.full_name} />
            <Field id="phone_number" label="10-digit mobile number" type="tel" autoComplete="tel" value={data.phone_number} onChange={set} error={errors.phone_number} />
            <Field id="city" label="City" autoComplete="address-level2" value={data.city} onChange={set} error={errors.city} />
            <Field
              id="employment_type"
              label="Employment type"
              as="select"
              value={data.employment_type}
              onChange={set}
              error={errors.employment_type}
            >
              <option value="">Select</option>
              {EMPLOYMENT_TYPES.map((value) => (
                <option key={value} value={value}>{value}</option>
              ))}
            </Field>
            {data.employment_type === 'Student' && (
              <Field id="year_in_college" label="Year in college (optional)" value={data.year_in_college} onChange={set} error={errors.year_in_college} />
            )}
            <Field id="pan_number" label="PAN number" autoComplete="off" value={data.pan_number} onChange={set} error={errors.pan_number} />
            <Field id="date_of_birth" label="Date of birth" type="date" value={data.date_of_birth} onChange={set} error={errors.date_of_birth} />
            <Field
              id="employer_name"
              label={data.employment_type === 'Student' ? 'College / institution name' : 'Employer name'}
              value={data.employer_name}
              onChange={set}
              error={errors.employer_name}
            />
          </>
        )}
        <Field id="email" label="Email" type="email" autoComplete="email" value={data.email} onChange={set} error={errors.email} />
        <Field
          id="password"
          label="Password"
          type={show ? 'text' : 'password'}
          autoComplete={reg ? 'new-password' : 'current-password'}
          value={data.password}
          onChange={set}
          error={errors.password}
        />
        {reg && (
          <Field
            id="confirm_password"
            label="Confirm password"
            type={show ? 'text' : 'password'}
            autoComplete="new-password"
            value={data.confirm_password}
            onChange={set}
            error={errors.confirm_password}
          />
        )}
        <button type="button" className="link" aria-pressed={show} onClick={() => setShow(!show)}>
          {show ? 'Hide password' : 'Show password'}
        </button>
        <button className="btn primary lg" disabled={busy}>
          {busy ? (reg ? 'Creating account...' : 'Signing in...') : reg ? 'Register' : 'Login'}
        </button>
        {formError && <p className="error" role="alert">{formError}</p>}
      </form>
      <button type="button" className="link" onClick={switchMode}>
        {reg ? 'Have an account? Login' : 'New here? Create an account'}
      </button>
    </section>
  )
}
