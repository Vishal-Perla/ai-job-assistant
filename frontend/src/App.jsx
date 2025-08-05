import React, { useState, useEffect, useRef } from 'react'
import axios from 'axios'
import './App.css'

// your logo colors
const COLORS = ['#EA4335', '#4285F4', '#34A853', '#FBBC05']

function colorize(text) {
  return Array.from(text).map((char, i) => (
    <span key={i} style={{ color: COLORS[i % COLORS.length] }}>
      {char}
    </span>
  ))
}

// Render plain text or JSON code blocks
function renderMessageContent(text) {
  // detect a ```json block
  if (text.startsWith('```json')) {
    const jsonContent = text.replace(/^```json\s*/, '').replace(/```$/, '')
    return (
      <pre style={{ background: '#222', color: '#0f0', padding: '1rem', borderRadius: '0.5rem', overflowX: 'auto' }}>
        {jsonContent}
      </pre>
    )
  }
  // otherwise fall back to simple paragraphs
  return text.split('\n').map((line, i) => <p key={i} style={{ margin: '0.5em 0' }}>{line}</p>)
}

function parseJobsFromText(text) { /* ...unchanged... */ }

function App() {
  const [session, setSession] = useState(null)
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [resume, setResume] = useState('')
  const [jdText, setJdText] = useState('')
  const [lastJobs, setLastJobs] = useState([])
  const [selected, setSelected] = useState([])
  const [loading, setLoading] = useState(false)
  const bottomRef = useRef()

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  useEffect(() => {
    setSelected([])
  }, [lastJobs])

  const sendMessage = async () => {
    /* ...unchanged... */
  }

  const generateCoverLetter = async (job) => {
    /* ...unchanged... */
  }

  // —— updated interview generator —— 
  const generateInterview = async () => {
    if (!jdText.trim()) return
    setLoading(true)
    try {
      const { data } = await axios.post('http://localhost:9000/interview', {
        session_id: session,
        job_description: jdText
      })

      // format as one JSON block
      const pkg = data.interview_package
      const jsonBlock = '```json\n' + JSON.stringify(pkg, null, 2) + '\n```'

      setMessages(ms => [
        ...ms,
        { from: 'bot', text: '🎯 Here’s your custom 5-question interview package (with full metadata):' },
        { from: 'bot', text: jsonBlock }
      ])
    } catch (e) {
      setMessages(ms => [...ms, { from:'bot', text: 'Error: '+e.message }])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app-container">
      <div className="chat-card">
        {/* header */}
        <header className="header">
          <h1 className="logo">
            {Array.from("Liba Space").map((c,i) => (
              <span key={i} style={{ color: COLORS[i % COLORS.length] }}>{c}</span>
            ))}
            <span style={{ color: "#fff" }}> – </span>
            <span style={{ color: "#EA4335" }}>AI</span>{' '}
            <span style={{ color: "#4285F4" }}>Job</span>{' '}
            <span style={{ color: "#34A853" }}>Assistant</span>
          </h1>
          <p className="subhead">
            Hi There! Paste your resume (or LinkedIn URL) below, then tell me what job you want.
          </p>
        </header>

        {/* resume textarea */}
        <div style={{ padding: '1rem', background: '#222', color: '#fff' }}>
          <textarea
            value={resume}
            onChange={e => setResume(e.target.value)}
            rows={4}
            style={{
              width: '100%',
              padding: '0.5rem',
              borderRadius: '0.5rem',
              border: '1px solid #555',
              background: '#333',
              color: '#fff'
            }}
            placeholder="Paste your resume or LinkedIn URL here…"
          />
        </div>

        {/* job preference input */}
        <footer className="input-area">
          <input
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && sendMessage()}
            disabled={loading}
            placeholder="e.g. Software Engineer, 100k–120k, Entry-Level, AI, San Jose"
          />
          <button onClick={sendMessage} disabled={loading}>
            {loading ? '…Sending' : 'Send'}
          </button>
        </footer>

        {/* job description textarea */}
        <div style={{ padding: '1rem', background: '#222', color: '#fff', marginTop: '1rem' }}>
          <p style={{ margin: '0 0 0.5rem' }}><strong>Paste Job Description for Interview Prep:</strong></p>
          <textarea
            value={jdText}
            onChange={e => setJdText(e.target.value)}
            rows={6}
            style={{
              width: '100%',
              padding: '0.5rem',
              borderRadius: '0.5rem',
              border: '1px solid #555',
              background: '#333',
              color: '#fff'
            }}
            placeholder="Full job description…"
          />
          <button
            onClick={generateInterview}
            disabled={!jdText || loading}
            style={{
              marginTop: '0.5rem',
              padding: '0.5rem 1rem',
              background: '#FBBC05',
              color: '#000',
              border: 'none',
              borderRadius: '0.5rem',
              cursor: jdText && !loading ? 'pointer' : 'not-allowed'
            }}
          >
            Generate Interview Questions
          </button>
        </div>

        {/* chat messages */}
        <main className="chat-window">
          {messages.map((m,i) => {
            const isUser = m.from === 'user'
            return (
              <div key={i} className={`message ${isUser ? 'user' : 'bot'}`}>
                <strong>
                  {isUser
                    ? <span style={{ color: '#fff' }}>💬 You:</span>
                    : <span style={{ color: '#fff' }}>🤖 Liba Space Assistant:</span>}
                </strong>
                <div className="message-text">
                  {renderMessageContent(m.text)}
                </div>
              </div>
            )
          })}
          <div ref={bottomRef}/>
        </main>

        {/* cover letter buttons */}
        {selected.length > 0 && (
          <div style={{ padding: '0.5rem 1rem', textAlign: 'right' }}>
            {selected.map(i => {
              const job = lastJobs[i]
              return (
                <button
                  key={i}
                  onClick={() => generateCoverLetter(job)}
                  disabled={!resume || loading}
                  style={{
                    margin: '0.25rem',
                    padding: '0.5rem 1rem',
                    background: '#34A853',
                    color: '#fff',
                    border: 'none',
                    borderRadius: '0.5rem',
                    cursor: resume && !loading ? 'pointer' : 'not-allowed'
                  }}
                >
                  Generate Cover Letter for {job.title}
                </button>
              )
            })}
          </div>
        )}

      </div>
    </div>
  )
}

export default App
