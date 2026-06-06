import { Link } from 'react-router-dom';
import { useAuth } from '../../contexts/AuthContext';
import {
  ArrowRight,
  MessageSquare,
  Database,
  Globe,
  Sparkles,
  Bot,
  Shield,
  Zap,
  ChevronRight,
  Code2,
  Layers,
} from 'lucide-react';
import './Landing.css';

export default function Landing() {
  const { isAuthenticated } = useAuth();

  return (
    <div className="landing">
      {/* ── Ambient Background ──────────────────────────────────────────── */}
      <div className="landing__bg">
        <div className="landing__orb landing__orb--1" />
        <div className="landing__orb landing__orb--2" />
        <div className="landing__orb landing__orb--3" />
        <div className="landing__grid-pattern" />
      </div>

      {/* ── Hero Section ────────────────────────────────────────────────── */}
      <section className="hero" id="hero">
        <div className="container hero__container">
          <div className="hero__content">
            <div className="hero__badge animate-fade-in-up">
              <Sparkles size={14} />
              <span>AI-Powered Agent Creation</span>
            </div>

            <h1 className="hero__title animate-fade-in-up delay-1">
              Build Intelligent Agents
              <span className="hero__title-gradient"> Through Conversation</span>
            </h1>

            <p className="hero__subtitle animate-fade-in-up delay-2">
              Describe your use case, and our AI assistant builds production-ready
              RAG and NL2SQL chatbots — deployed instantly to a custom frontend.
              No code required.
            </p>

            <div className="hero__actions animate-fade-in-up delay-3">
              {isAuthenticated ? (
                <Link to="/dashboard" className="btn btn-primary btn-lg" id="hero-cta">
                  Go to Dashboard
                  <ArrowRight size={18} />
                </Link>
              ) : (
                <>
                  <Link to="/register" className="btn btn-primary btn-lg" id="hero-cta">
                    Start Building Free
                    <ArrowRight size={18} />
                  </Link>
                  <Link to="/login" className="btn btn-secondary btn-lg" id="hero-secondary">
                    Sign In
                    <ChevronRight size={18} />
                  </Link>
                </>
              )}
            </div>

            <div className="hero__stats animate-fade-in-up delay-4">
              <div className="hero__stat">
                <span className="hero__stat-number">10x</span>
                <span className="hero__stat-label">Faster Development</span>
              </div>
              <div className="hero__stat-divider" />
              <div className="hero__stat">
                <span className="hero__stat-number">Zero</span>
                <span className="hero__stat-label">Code Required</span>
              </div>
              <div className="hero__stat-divider" />
              <div className="hero__stat">
                <span className="hero__stat-number">100%</span>
                <span className="hero__stat-label">Custom Deployment</span>
              </div>
            </div>
          </div>

          {/* Hero Visual */}
          <div className="hero__visual animate-fade-in-up delay-3">
            <div className="hero__card glass">
              <div className="hero__card-header">
                <div className="hero__card-dots">
                  <span /><span /><span />
                </div>
                <span className="hero__card-title">AgentBuilder Chat</span>
              </div>
              <div className="hero__chat">
                <div className="hero__msg hero__msg--bot">
                  <Bot size={16} className="hero__msg-icon" />
                  <div className="hero__msg-bubble">
                    What kind of agent would you like to build today?
                  </div>
                </div>
                <div className="hero__msg hero__msg--user">
                  <div className="hero__msg-bubble">
                    A customer support bot that can query our product database
                  </div>
                </div>
                <div className="hero__msg hero__msg--bot">
                  <Bot size={16} className="hero__msg-icon" />
                  <div className="hero__msg-bubble">
                    I'll create an NL2SQL agent for you. What database are you using?
                    <span className="hero__typing">
                      <span /><span /><span />
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* ── Features Section ────────────────────────────────────────────── */}
      <section className="features" id="features">
        <div className="container">
          <div className="section-header">
            <span className="section-tag">Features</span>
            <h2 className="section-title">Everything You Need to Build AI Agents</h2>
            <p className="section-subtitle">
              A complete toolkit for creating, customizing, and deploying
              intelligent chatbots — all through natural language.
            </p>
          </div>

          <div className="features__grid">
            <div className="feature-card glass">
              <div className="feature-card__icon feature-card__icon--purple">
                <MessageSquare size={24} />
              </div>
              <h3 className="feature-card__title">Conversational Builder</h3>
              <p className="feature-card__desc">
                Simply chat with our AI to define your agent's capabilities.
                No forms, no config files — just conversation.
              </p>
            </div>

            <div className="feature-card glass">
              <div className="feature-card__icon feature-card__icon--teal">
                <Database size={24} />
              </div>
              <h3 className="feature-card__title">RAG & NL2SQL</h3>
              <p className="feature-card__desc">
                Build agents that understand documents (RAG) or query databases
                using natural language (NL2SQL) — or both.
              </p>
            </div>

            <div className="feature-card glass">
              <div className="feature-card__icon feature-card__icon--blue">
                <Globe size={24} />
              </div>
              <h3 className="feature-card__title">Instant Deployment</h3>
              <p className="feature-card__desc">
                Every agent gets its own custom frontend URL. Share it with your
                team or embed it in your product.
              </p>
            </div>

            <div className="feature-card glass">
              <div className="feature-card__icon feature-card__icon--orange">
                <Shield size={24} />
              </div>
              <h3 className="feature-card__title">Secure by Default</h3>
              <p className="feature-card__desc">
                Enterprise-grade security with data isolation, encrypted
                connections, and role-based access control.
              </p>
            </div>

            <div className="feature-card glass">
              <div className="feature-card__icon feature-card__icon--pink">
                <Code2 size={24} />
              </div>
              <h3 className="feature-card__title">Fully Customizable</h3>
              <p className="feature-card__desc">
                Fine-tune prompts, adjust behavior, set guardrails, and style
                the frontend to match your brand.
              </p>
            </div>

            <div className="feature-card glass">
              <div className="feature-card__icon feature-card__icon--green">
                <Layers size={24} />
              </div>
              <h3 className="feature-card__title">Multi-Agent Ready</h3>
              <p className="feature-card__desc">
                Create multiple agents for different use cases and manage them
                all from a single dashboard.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* ── How It Works ────────────────────────────────────────────────── */}
      <section className="how-it-works" id="how-it-works">
        <div className="container">
          <div className="section-header">
            <span className="section-tag">How It Works</span>
            <h2 className="section-title">Three Steps to Your AI Agent</h2>
            <p className="section-subtitle">
              From idea to deployed chatbot in minutes, not months.
            </p>
          </div>

          <div className="steps">
            <div className="step">
              <div className="step__number">01</div>
              <div className="step__content">
                <h3 className="step__title">Describe Your Use Case</h3>
                <p className="step__desc">
                  Chat with our builder bot about what you need. It asks smart
                  follow-up questions to understand your requirements deeply.
                </p>
              </div>
              <div className="step__icon">
                <MessageSquare size={32} />
              </div>
            </div>

            <div className="step__connector">
              <div className="step__line" />
            </div>

            <div className="step">
              <div className="step__number">02</div>
              <div className="step__content">
                <h3 className="step__title">AI Builds Your Agent</h3>
                <p className="step__desc">
                  Our platform automatically configures the RAG pipeline, NL2SQL
                  connections, prompt engineering, and safety guardrails.
                </p>
              </div>
              <div className="step__icon">
                <Zap size={32} />
              </div>
            </div>

            <div className="step__connector">
              <div className="step__line" />
            </div>

            <div className="step">
              <div className="step__number">03</div>
              <div className="step__content">
                <h3 className="step__title">Deploy & Share</h3>
                <p className="step__desc">
                  Your agent is deployed to a custom frontend instantly. Get a
                  shareable URL and start serving users immediately.
                </p>
              </div>
              <div className="step__icon">
                <Globe size={32} />
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* ── CTA Section ─────────────────────────────────────────────────── */}
      <section className="cta-section">
        <div className="container">
          <div className="cta-card glass">
            <div className="cta-card__glow" />
            <h2 className="cta-card__title">Ready to Build Your First Agent?</h2>
            <p className="cta-card__desc">
              Join the platform and start creating intelligent chatbots in minutes.
              No credit card required.
            </p>
            <Link
              to={isAuthenticated ? '/dashboard' : '/register'}
              className="btn btn-primary btn-lg"
              id="cta-btn"
            >
              {isAuthenticated ? 'Go to Dashboard' : 'Get Started for Free'}
              <ArrowRight size={18} />
            </Link>
          </div>
        </div>
      </section>

      {/* ── Footer ──────────────────────────────────────────────────────── */}
      <footer className="footer">
        <div className="container footer__inner">
          <div className="footer__brand">
            <div className="navbar__logo">
              <div className="navbar__logo-icon">
                <Zap size={18} />
              </div>
              <span className="navbar__logo-text">AgentBuilder</span>
            </div>
            <p className="footer__tagline">
              Build intelligent agents through conversation.
            </p>
          </div>
          <div className="footer__copyright">
            © {new Date().getFullYear()} AgentBuilder. All rights reserved.
          </div>
        </div>
      </footer>
    </div>
  );
}
