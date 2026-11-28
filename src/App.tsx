import { useEffect, useMemo, useState } from 'react'
import { ArrowIcon, Brand, CheckIcon } from './components/Brand'
import { GiftCard } from './components/GiftCard'
import { gifts, orders, peso, type Gift } from './mock/data'

type Role = 'buyer' | 'vendor' | 'rider' | 'admin'
type Page = 'landing' | 'login' | 'discover' | 'recommendations' | 'cart' | 'checkout' | 'orders' | 'profile' | 'vendor' | 'rider' | 'admin'

const routeFor: Record<Page, string> = {
  landing: '/',
  login: '/login',
  discover: '/app/gift',
  recommendations: '/app/recommendations',
  cart: '/cart',
  checkout: '/checkout',
  orders: '/app/orders',
  profile: '/app/profile',
  vendor: '/vendor/dashboard',
  rider: '/rider/dashboard',
  admin: '/admin/dashboard',
}

function pageFromPath(path: string): Page {
  if (path.startsWith('/login')) return 'login'
  if (path.startsWith('/app/gift')) return 'discover'
  if (path.startsWith('/app/recommendations')) return 'recommendations'
  if (path.startsWith('/app/orders') || path.startsWith('/app/delivery') || path.startsWith('/app/confirmed')) return 'orders'
  if (path.startsWith('/app/profile')) return 'profile'
  if (path.startsWith('/cart')) return 'cart'
  if (path.startsWith('/checkout')) return 'checkout'
  if (path.startsWith('/vendor')) return 'vendor'
  if (path.startsWith('/rider')) return 'rider'
  if (path.startsWith('/admin')) return 'admin'
  if (path.startsWith('/gifts') || path.startsWith('/app/home')) return 'recommendations'
  return 'landing'
}

export default function App() {
  const [page, setPage] = useState<Page>(() => pageFromPath(location.pathname))
  const [cart, setCart] = useState<Gift | null>(() => {
    const saved = localStorage.getItem('zippo-cart')
    return saved ? JSON.parse(saved) : null
  })
  const [notice, setNotice] = useState('')

  useEffect(() => {
    const handler = () => setPage(pageFromPath(location.pathname))
    addEventListener('popstate', handler)
    return () => removeEventListener('popstate', handler)
  }, [])

  const navigate = (next: Page) => {
    history.pushState({}, '', routeFor[next])
    setPage(next)
    scrollTo({ top: 0, behavior: 'smooth' })
  }

  const addToCart = (gift: Gift) => {
    setCart(gift)
    localStorage.setItem('zippo-cart', JSON.stringify(gift))
    setNotice(`${gift.name} added to your one-shop cart.`)
    setTimeout(() => setNotice(''), 2800)
    navigate('cart')
  }

  const role = page === 'vendor' ? 'vendor' : page === 'rider' ? 'rider' : page === 'admin' ? 'admin' : 'buyer'
  return (
    <div className="app">
      {notice && <div className="toast" role="status"><CheckIcon />{notice}</div>}
      {page === 'landing' ? (
        <Landing navigate={navigate} />
      ) : page === 'login' ? (
        <AuthPage navigate={navigate} />
      ) : (
        <>
          <AppHeader role={role} cart={cart} navigate={navigate} />
          <main>
            {page === 'discover' && <GiftWizard navigate={navigate} />}
            {page === 'recommendations' && <Recommendations onAdd={addToCart} navigate={navigate} />}
            {page === 'cart' && <Cart gift={cart} navigate={navigate} />}
            {page === 'checkout' && <Checkout gift={cart} navigate={navigate} />}
            {page === 'orders' && <BuyerOrders navigate={navigate} />}
            {page === 'profile' && <BuyerProfile />}
            {page === 'vendor' && <VendorPortal />}
            {page === 'rider' && <RiderPortal />}
            {page === 'admin' && <AdminPortal />}
          </main>
        </>
      )}
    </div>
  )
}

function Landing({ navigate }: { navigate: (page: Page) => void }) {
  return (
    <>
      <header className="public-header">
        <button className="logo-button" onClick={() => navigate('landing')}><Brand /></button>
        <nav aria-label="Main navigation">
          <a href="#gifts">Browse gifts</a><a href="#how">How it works</a><button onClick={() => navigate('vendor')}>Vendor Centre</button><button onClick={() => navigate('rider')}>Become a rider</button>
        </nav>
        <div className="header-actions"><button className="link-button" onClick={() => navigate('login')}>Sign in</button><button className="button small" onClick={() => navigate('discover')}>Find my gift</button></div>
      </header>
      <main>
        <section className="hero">
          <div className="hero-copy">
            <div className="eyebrow">Local gifting, made thoughtful</div>
            <h1>Find the perfect gift.<br /><em>We’ll handle the rest.</em></h1>
            <p>Thoughtful gifts from local shops, matched to your budget and delivered right on time in Olongapo City.</p>
            <div className="hero-actions"><button className="button large" onClick={() => navigate('discover')}>Find my gift <ArrowIcon /></button><button className="button secondary large" onClick={() => navigate('recommendations')}>Browse gifts</button></div>
            <div className="trust-row"><span><CheckIcon /> Budget-safe picks</span><span><CheckIcon /> Local shops</span><span><CheckIcon /> Cash on delivery</span></div>
          </div>
          <div className="hero-image"><img src="/gift-editorial.png" alt="A curated gift box, flowers, chocolates and celebration cake" /><div className="floating-card"><span>Delivering in</span><strong>Olongapo City</strong><small>Scheduled delivery slots</small></div></div>
        </section>

        <section className="occasion-section" id="gifts">
          <div className="section-heading"><div><span className="eyebrow">Start with the moment</span><h2>What are we celebrating?</h2></div><button className="text-button" onClick={() => navigate('discover')}>See all occasions <ArrowIcon /></button></div>
          <div className="occasion-grid">
            {['Birthday', 'Anniversary', 'Graduation', 'Congratulations', 'Thank you', 'Just because'].map((item, index) => <button onClick={() => navigate('discover')} className="occasion-card" key={item}><span className={`occasion-art art-${index + 1}`}><i /></span><strong>{item}</strong><small>Find a thoughtful match</small></button>)}
          </div>
        </section>

        <section className="featured-section">
          <div className="section-heading"><div><span className="eyebrow">Curated nearby</span><h2>Small gifts, big feeling</h2></div><p>Sample catalog from fictional local shops</p></div>
          <div className="gift-grid">{gifts.slice(0, 3).map((gift) => <GiftCard key={gift.id} gift={gift} onAdd={() => navigate('recommendations')} />)}</div>
        </section>

        <section className="steps-section" id="how">
          <div className="steps-intro"><span className="eyebrow light">Simple by design</span><h2>From “I need a gift”<br />to ready in minutes.</h2><p>Tell us about the moment. We’ll narrow a local catalog to a few clear, budget-safe choices.</p><button className="button white" onClick={() => navigate('discover')}>Start a gift request</button></div>
          <div className="steps-list">{[['01', 'Tell us the occasion', 'Share who it’s for, your budget, and the delivery window.'], ['02', 'Choose from three picks', 'See a few available gifts with a clear reason for each.'], ['03', 'Schedule with confidence', 'Review fees, choose who pays cash, and follow the delivery.']].map(([n, title, copy]) => <div className="step" key={n}><b>{n}</b><div><h3>{title}</h3><p>{copy}</p></div></div>)}</div>
        </section>

        <section className="local-section" id="local"><div><span className="eyebrow">Made for the city</span><h2>Good gifts. Local hands.</h2><p>ZIPPO helps neighborhood makers and shops meet thoughtful buyers while keeping delivery expectations clear.</p><div className="local-stats"><span><strong>10</strong> sample shops</span><span><strong>3</strong> curated picks</span><span><strong>1</strong> easy checkout</span></div></div><div className="local-card"><Brand light /><p>Grow with ZIPPO.</p><div className="partner-actions"><button className="button white" onClick={() => navigate('vendor')}>Open Vendor Centre</button><button className="partner-link" onClick={() => navigate('rider')}>Go to Rider Portal <ArrowIcon /></button></div></div></section>
      </main>
      <footer><Brand light /><p>Frontend demonstration for Olongapo City. Catalogs, delivery estimates, shops, riders, and tracking are simulated.</p><div><a href="#gifts">Gifts</a><button onClick={() => navigate('vendor')}>Vendor Centre</button><button onClick={() => navigate('rider')}>Rider Portal</button><button onClick={() => navigate('admin')}>Operations</button></div></footer>
    </>
  )
}

function AuthPage({ navigate }: { navigate: (page: Page) => void }) {
  const [mode, setMode] = useState<'signin' | 'register' | 'forgot' | 'verify'>('signin')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState('')
  const demoAccounts: { role: Role; title: string; copy: string; page: Page; initials: string }[] = [
    { role: 'buyer', title: 'Buyer', copy: 'Shop, checkout, and track gifts', page: 'recommendations', initials: 'B' },
    { role: 'vendor', title: 'Vendor', copy: 'Manage orders, products, and payouts', page: 'vendor', initials: 'V' },
    { role: 'rider', title: 'Rider', copy: 'Accept jobs and manage cash', page: 'rider', initials: 'R' },
    { role: 'admin', title: 'Operations', copy: 'Dispatch, reconcile, and inspect', page: 'admin', initials: 'O' },
  ]
  const submit = (event: React.FormEvent) => {
    event.preventDefault()
    setLoading(true)
    setTimeout(() => {
      setLoading(false)
      if (mode === 'forgot') {
        setMessage('A simulated reset link has been prepared. No email was sent.')
      } else if (mode === 'register') {
        setMode('verify')
      } else {
        navigate('recommendations')
      }
    }, 650)
  }
  const useDemo = (page: Page) => {
    setLoading(true)
    setTimeout(() => navigate(page), 350)
  }
  if (mode === 'verify') {
    return <div className="auth-page"><AuthAside /><section className="auth-panel"><button className="auth-back" onClick={() => setMode('register')}>← Back</button><div className="auth-form-wrap"><span className="auth-icon"><CheckIcon /></span><span className="eyebrow">Phone verification</span><h1>Check your mobile</h1><p>Enter the six-digit demo code sent to your phone. Verification is simulated in this frontend.</p><div className="otp-row">{[0,1,2,3,4,5].map(i => <input key={i} inputMode="numeric" maxLength={1} aria-label={`Digit ${i+1}`} />)}</div><button className="button full" onClick={() => navigate('recommendations')}>Verify and continue</button><button className="plain-link auth-center">Resend demo code</button></div></section></div>
  }
  return (
    <div className="auth-page">
      <AuthAside />
      <section className="auth-panel">
        <button className="auth-back" onClick={() => navigate('landing')}>← Back to ZIPPO</button>
        <div className="auth-form-wrap">
          <Brand />
          <div className="auth-heading">
            <span className="eyebrow">{mode === 'register' ? 'Create your account' : mode === 'forgot' ? 'Account recovery' : 'Welcome back'}</span>
            <h1>{mode === 'register' ? 'Start sending thoughtful gifts.' : mode === 'forgot' ? 'Reset your password.' : 'Sign in to ZIPPO.'}</h1>
            <p>{mode === 'register' ? 'Create a buyer account. Vendor and rider applications use their dedicated portals.' : mode === 'forgot' ? 'Enter your email to prepare a simulated reset link.' : 'Continue to your orders, shop, or operations workspace.'}</p>
          </div>
          <form onSubmit={submit}>
            {mode === 'register' && <label className="field-label">Full name<input required placeholder="Your name" /></label>}
            <label className="field-label">Email address<input required type="email" value={email} onChange={e => setEmail(e.target.value)} placeholder="you@example.com" /></label>
            {mode !== 'forgot' && <label className="field-label">Password<div className="password-field"><input required type={showPassword ? 'text' : 'password'} value={password} onChange={e => setPassword(e.target.value)} placeholder={mode === 'register' ? 'At least 8 characters' : 'Enter your password'} /><button type="button" onClick={() => setShowPassword(!showPassword)}>{showPassword ? 'Hide' : 'Show'}</button></div></label>}
            {mode === 'register' && <label className="field-label">Mobile number<input required type="tel" placeholder="+63 9XX XXX XXXX" /></label>}
            {mode === 'signin' && <div className="auth-options"><label><input type="checkbox" /> Remember me</label><button type="button" onClick={() => { setMode('forgot'); setMessage('') }}>Forgot password?</button></div>}
            {mode === 'register' && <label className="check-row"><input required type="checkbox" /> I agree to the Terms and Privacy Notice for this demo.</label>}
            {message && <div className="auth-message"><CheckIcon />{message}</div>}
            <button className="button full auth-submit" disabled={loading}>{loading ? 'Please wait…' : mode === 'register' ? 'Create account' : mode === 'forgot' ? 'Prepare reset link' : 'Sign in'}</button>
          </form>
          {mode !== 'forgot' && <><div className="auth-divider"><span>or use a demo account</span></div><div className="demo-accounts">{demoAccounts.map(account => <button onClick={() => useDemo(account.page)} key={account.role}><span>{account.initials}</span><div><strong>{account.title}</strong><small>{account.copy}</small></div><ArrowIcon /></button>)}</div></>}
          <div className="auth-switch">{mode === 'signin' ? <>New to ZIPPO? <button onClick={() => setMode('register')}>Create an account</button></> : mode === 'register' ? <>Already have an account? <button onClick={() => setMode('signin')}>Sign in</button></> : <button onClick={() => setMode('signin')}>Return to sign in</button>}</div>
          <p className="auth-disclaimer">Frontend simulation only. Demo sign-in does not authenticate, send OTPs, or create persistent accounts.</p>
        </div>
      </section>
    </div>
  )
}

function AuthAside() {
  return <aside className="auth-aside"><div className="auth-aside-overlay" /><div className="auth-brand"><Brand light /></div><div className="auth-quote"><span className="eyebrow light">Made for meaningful moments</span><h2>A thoughtful gift is closer than you think.</h2><p>Discover local gifts, stay within budget, and schedule every surprise with clarity.</p><div className="auth-proof"><span><CheckIcon /> Cash on delivery</span><span><CheckIcon /> Budget-safe picks</span><span><CheckIcon /> Local-first catalog</span></div></div><small>Olongapo City · Frontend demonstration</small></aside>
}

function AppHeader({ role, cart, navigate }: { role: Role; cart: Gift | null; navigate: (page: Page) => void }) {
  return (
    <header className="app-header">
      <button className="logo-button" onClick={() => navigate('landing')}><Brand light /></button>
      <nav>
        {role === 'buyer' && <><button onClick={() => navigate('recommendations')}>Gifts</button><button onClick={() => navigate('discover')}>Gift finder</button><button onClick={() => navigate('orders')}>My orders</button><button onClick={() => navigate('profile')}>Profile</button></>}
        {role !== 'buyer' && <span className="portal-title">{role === 'vendor' ? 'Vendor workspace' : role === 'rider' ? 'Rider shift' : 'Operations control'}</span>}
      </nav>
      <div className="app-header-actions">{role === 'buyer' && <button className="cart-button" onClick={() => navigate('cart')}>Cart <b>{cart ? 1 : 0}</b></button>}<button className="avatar" aria-label="Sign out of demo" title="Sign out of demo" onClick={() => navigate('login')}>{role === 'buyer' ? 'MS' : role.charAt(0).toUpperCase()}</button></div>
    </header>
  )
}

function GiftWizard({ navigate }: { navigate: (page: Page) => void }) {
  const [step, setStep] = useState(1)
  const [occasion, setOccasion] = useState('Birthday')
  const [relationship, setRelationship] = useState('Close friend')
  const [budget, setBudget] = useState(700)
  const [area, setArea] = useState('East Bajac-Bajac')
  const labels = ['Occasion', 'Recipient', 'Budget', 'Delivery', 'Review']
  return (
    <div className="wizard-page">
      <div className="wizard-top"><button className="back-link" onClick={() => step > 1 ? setStep(step - 1) : navigate('landing')}>← Back</button><div><span className="eyebrow">Thoughtful in a few details</span><h1>Let’s find the right gift</h1></div><span className="save-status"><CheckIcon /> Saved locally</span></div>
      <div className="progress">{labels.map((label, i) => <div className={i + 1 <= step ? 'active' : ''} key={label}><span>{i + 1 < step ? <CheckIcon /> : i + 1}</span><small>{label}</small></div>)}</div>
      <div className="wizard-card">
        {step === 1 && <WizardChoice title="What’s the occasion?" subtitle="Choose the moment that best fits." options={['Birthday', 'Anniversary', 'Graduation', 'Congratulations', 'Thank you', 'Just because', 'Other']} value={occasion} setValue={setOccasion} />}
        {step === 2 && <><WizardChoice title="Who are we celebrating?" subtitle="A little context helps us make better suggestions." options={['Partner', 'Close friend', 'Parent', 'Sibling', 'Colleague', 'Teacher']} value={relationship} setValue={setRelationship} /><label className="field-label">A few interests, if you’d like<input placeholder="e.g. flowers, chocolate, quiet mornings" /></label></>}
        {step === 3 && <div className="budget-step"><span className="eyebrow">Your limit stays protected</span><h2>What’s your gift budget?</h2><p>We only show available items at or below this product budget. Delivery and service fees are shown separately.</p><div className="budget-value">{peso(budget)}</div><input aria-label="Gift budget" className="range" type="range" min="200" max="1500" step="50" value={budget} onChange={(e) => setBudget(Number(e.target.value))} /><div className="range-labels"><span>₱200</span><span>₱1,500</span></div><div className="preset-row">{[300, 500, 700, 1000].map(n => <button onClick={() => setBudget(n)} className={budget === n ? 'selected' : ''} key={n}>{peso(n)}</button>)}</div></div>}
        {step === 4 && <div><span className="eyebrow">Mock delivery quote</span><h2>Where and when should it arrive?</h2><p className="form-intro">We’ll check sample availability for your preferred area and schedule.</p><div className="form-grid"><label className="field-label">Recipient area<select value={area} onChange={(e) => setArea(e.target.value)}><option>East Bajac-Bajac</option><option>West Bajac-Bajac</option><option>Barretto</option><option>Kalaklan</option></select></label><label className="field-label">Date<input type="date" defaultValue="2026-12-03" /></label><label className="field-label full">Address or landmark<input placeholder="Street, building, or nearby landmark" /></label></div><div className="slot-grid">{['11:00 AM–12:00 PM', '2:00–3:00 PM', '4:30–5:30 PM'].map((slot, i) => <button className={i === 1 ? 'selected' : ''} key={slot}><strong>{slot}</strong><small>{i === 1 ? 'Best availability' : 'Estimated slot'}</small></button>)}</div></div>}
        {step === 5 && <div><span className="eyebrow">One last look</span><h2>Your gift request</h2><p className="form-intro">We’ll filter available gifts, personalize the options, then check delivery feasibility.</p><div className="review-list"><Review label="Occasion" value={occasion} onEdit={() => setStep(1)} /><Review label="Recipient" value={relationship} onEdit={() => setStep(2)} /><Review label="Product budget" value={peso(budget)} onEdit={() => setStep(3)} /><Review label="Delivery" value={`${area} · 2:00–3:00 PM`} onEdit={() => setStep(4)} /></div><div className="promise"><CheckIcon /><div><strong>Your budget is a hard limit.</strong><span>No recommended item will cost more than {peso(budget)}.</span></div></div></div>}
        <div className="wizard-actions"><button className="button secondary" disabled={step === 1} onClick={() => setStep(step - 1)}>Previous</button><span>Step {step} of 5</span><button className="button" onClick={() => step < 5 ? setStep(step + 1) : navigate('recommendations')}>{step === 5 ? 'Find my gift' : 'Continue'} <ArrowIcon /></button></div>
      </div>
    </div>
  )
}

function WizardChoice({ title, subtitle, options, value, setValue }: { title: string; subtitle: string; options: string[]; value: string; setValue: (v: string) => void }) {
  return <div><span className="eyebrow">Make it personal</span><h2>{title}</h2><p className="form-intro">{subtitle}</p><div className="choice-grid">{options.map((option) => <button className={value === option ? 'selected' : ''} onClick={() => setValue(option)} key={option}><span className="choice-mark">{option.charAt(0)}</span><strong>{option}</strong>{value === option && <CheckIcon />}</button>)}</div></div>
}

function Review({ label, value, onEdit }: { label: string; value: string; onEdit: () => void }) {
  return <div><span>{label}</span><strong>{value}</strong><button onClick={onEdit}>Edit</button></div>
}

function Recommendations({ onAdd, navigate }: { onAdd: (gift: Gift) => void; navigate: (page: Page) => void }) {
  const [category, setCategory] = useState('All')
  const filtered = category === 'All' ? gifts : gifts.filter(g => g.category === category)
  return (
    <div className="catalog-page">
      <section className="results-hero"><div><span className="eyebrow light">Your curated shortlist</span><h1>Three thoughtful picks<br />for a close friend</h1><p>Birthday · Under ₱700 · Olongapo City</p></div><button className="button white" onClick={() => navigate('discover')}>Edit my request</button></section>
      <div className="results-note"><CheckIcon /><div><strong>Every pick respects your ₱700 product budget.</strong><span>Estimated fees are shown before checkout. Availability and delivery quotes are simulated.</span></div></div>
      <section className="recommend-section"><div className="section-heading"><div><span className="eyebrow">Recommended for your moment</span><h2>Your best matches</h2></div><p>Available from different sample local shops</p></div><div className="gift-grid">{gifts.slice(0, 3).map((gift, i) => <GiftCard gift={gift} key={gift.id} rank={i + 1} onAdd={onAdd} />)}</div></section>
      <section className="browse-section"><div className="section-heading"><div><span className="eyebrow">More within budget</span><h2>Browse all eligible gifts</h2></div></div><div className="filter-row">{['All', 'Flowers', 'Cakes', 'Chocolates', 'Gift Sets', 'Pastries'].map(c => <button className={category === c ? 'selected' : ''} onClick={() => setCategory(c)} key={c}>{c}</button>)}</div><div className="gift-grid compact">{filtered.map(gift => <GiftCard gift={gift} key={gift.id} onAdd={onAdd} />)}</div></section>
    </div>
  )
}

function Cart({ gift, navigate }: { gift: Gift | null; navigate: (page: Page) => void }) {
  if (!gift) return <EmptyState title="Your gift cart is empty" copy="Browse budget-safe gifts from sample local shops." action="Browse gifts" onAction={() => navigate('recommendations')} />
  return <div className="checkout-page"><div className="checkout-head"><span className="eyebrow">One-shop cart</span><h1>Your gift is almost ready</h1><p>R1 orders contain items from one vendor to keep preparation and delivery reliable.</p></div><div className="checkout-layout"><section className="panel"><div className="cart-item"><div className={`mini-visual ${gift.tone}`}><div className="gift-shape"><span /></div></div><div><span>{gift.shop}</span><h2>{gift.name}</h2><p>{gift.prep}</p><button className="plain-link" onClick={() => navigate('recommendations')}>Change gift</button></div><strong>{peso(gift.price)}</strong></div><label className="field-label">Gift note <small>Optional, max 300 characters</small><textarea maxLength={300} placeholder="Write a short message for the recipient..." /></label><label className="check-row"><input type="checkbox" /> Hide my name on the gift card</label></section><OrderSummary gift={gift} action="Continue to COD checkout" onAction={() => navigate('checkout')} /></div></div>
}

function OrderSummary({ gift, action, onAction }: { gift: Gift; action: string; onAction: () => void }) {
  const delivery = 60, service = 15
  return <aside className="summary-card"><h2>Order summary</h2><div><span>Gift subtotal</span><strong>{peso(gift.price)}</strong></div><div><span>Delivery estimate</span><strong>{peso(delivery)}</strong></div><div><span>Service fee</span><strong>{peso(service)}</strong></div><hr /><div className="summary-total"><span>Exact cash due</span><strong>{peso(gift.price + delivery + service)}</strong></div><p>Final delivery quote is confirmed before placing the order.</p><button className="button full" onClick={onAction}>{action} <ArrowIcon /></button><small className="secure-note">Cash on delivery only. No online payment.</small></aside>
}

function Checkout({ gift, navigate }: { gift: Gift | null; navigate: (page: Page) => void }) {
  const [payer, setPayer] = useState('buyer-dropoff')
  const [submitted, setSubmitted] = useState(false)
  const [loading, setLoading] = useState(false)
  if (!gift) return <EmptyState title="Add a gift before checkout" copy="Your selected gift and shop will appear here." action="Browse gifts" onAction={() => navigate('recommendations')} />
  if (submitted) return <Confirmation navigate={navigate} gift={gift} />
  const submit = () => { setLoading(true); setTimeout(() => { setLoading(false); setSubmitted(true) }, 900) }
  return <div className="checkout-page"><div className="checkout-head"><span className="eyebrow">Cash on delivery</span><h1>Delivery and payer details</h1><p>No card, e-wallet, or bank payment. Choose who will hand the exact cash to the rider.</p></div><div className="checkout-layout"><section className="panel"><h2>Who will pay the rider?</h2><div className="payer-options"><Payer id="buyer-dropoff" selected={payer} set={setPayer} title="Buyer at drop-off" copy="You’ll be at the recipient’s location and pay upon delivery." /><Payer id="prepay" selected={payer} set={setPayer} title="Buyer pre-pays in cash" copy="The rider collects from you before vendor pickup. Adds a stop and ₱35 fee." /><Payer id="recipient" selected={payer} set={setPayer} title="Recipient pays at drop-off" copy="Requires prior recipient acceptance and may spoil a surprise." /></div><h2 className="subheading">Contact and delivery</h2><div className="form-grid"><label className="field-label">Verified mobile number<input defaultValue="+63 917 ••• 2048" /></label><label className="field-label">Recipient name<input defaultValue="Alex Rivera" /></label><label className="field-label full">Delivery instructions<input placeholder="Gate color, unit, landmark, or contact notes" /></label></div><label className="check-row"><input type="checkbox" defaultChecked /> I confirm the order details and agree to the COD terms.</label></section><OrderSummary gift={gift} action={loading ? 'Placing demo order…' : 'Place COD order'} onAction={submit} /></div></div>
}

function Payer({ id, selected, set, title, copy }: { id: string; selected: string; set: (id: string) => void; title: string; copy: string }) {
  return <button className={selected === id ? 'selected' : ''} onClick={() => set(id)}><span className="radio"><i /></span><div><strong>{title}</strong><p>{copy}</p></div></button>
}

function Confirmation({ navigate, gift }: { navigate: (page: Page) => void; gift: Gift }) {
  return <div className="confirmation"><span className="success-mark"><CheckIcon /></span><span className="eyebrow">Demo order placed</span><h1>Thoughtfulness, scheduled.</h1><p>Your simulated order is awaiting acceptance from {gift.shop}. We’ll keep fulfillment and cash status separate.</p><div className="confirmation-card"><div><span>Order reference</span><strong>ZP-240119</strong></div><div><span>Estimated window</span><strong>2:00–3:00 PM</strong></div><div><span>Cash due</span><strong>{peso(gift.price + 75)}</strong></div><div><span>Payer</span><strong>Buyer at drop-off</strong></div></div><button className="button" onClick={() => navigate('orders')}>Track my demo order <ArrowIcon /></button><button className="plain-link" onClick={() => navigate('landing')}>Return home</button></div>
}

function BuyerOrders({ navigate }: { navigate: (page: Page) => void }) {
  return <div className="orders-page"><div className="page-title"><div><span className="eyebrow">Your account</span><h1>Orders & delivery</h1><p>Follow fulfillment and COD status independently.</p></div><button className="button" onClick={() => navigate('discover')}>Send another gift</button></div><div className="active-order"><div className="order-info"><span className="status-pill">Preparing</span><small>Order ZP-240118</small><h2>Blush Garden Bouquet</h2><p>Harbor Blooms · Today, estimated 2:00–3:00 PM</p><div className="timeline">{['Order placed', 'Vendor accepted', 'Preparing', 'Rider pickup', 'Delivered'].map((s, i) => <div className={i < 3 ? 'done' : ''} key={s}><i>{i < 2 ? <CheckIcon /> : ''}</i><span>{s}</span></div>)}</div></div><div className="map-mock"><div className="road one" /><div className="road two" /><span className="map-pin vendor">V</span><span className="map-pin drop">D</span><div className="map-label"><strong>Tracking starts after pickup</strong><span>Rider location is hidden for now.</span></div></div></div><div className="dual-status"><div><span>Fulfillment</span><strong>Vendor is preparing your gift</strong><p>Estimated ready time: 1:35 PM</p></div><div><span>Cash</span><strong>Cash not yet collected</strong><p>Exact amount due: ₱555</p></div></div></div>
}

function BuyerProfile() {
  const [saved, setSaved] = useState(false)
  return <div className="orders-page"><div className="page-title"><div><span className="eyebrow">Buyer account</span><h1>Profile & preferences</h1><p>Manage sample contact details, addresses, notifications, and sessions.</p></div></div><div className="settings-layout"><section className="data-card settings-form"><span className="eyebrow">Personal details</span><h2>Mika Santos</h2><div className="verified-line"><CheckIcon/><span>Mobile verified for demo COD orders</span></div><div className="form-grid"><label className="field-label">Full name<input defaultValue="Mika Santos" /></label><label className="field-label">Mobile<input defaultValue="+63 917 ••• 2048" /></label><label className="field-label full">Email<input defaultValue="mika@example.com" /></label><label className="field-label full">Default address<textarea defaultValue="Rizal Avenue, East Bajac-Bajac, Olongapo City" /></label></div><button className="button" onClick={() => setSaved(true)}>{saved?'Changes saved':'Save profile'}</button></section><aside className="data-card"><span className="eyebrow">Account controls</span><h2>Preferences</h2>{['Order status updates','Delivery reminders','Gift ideas and occasions'].map((item,i) => <label className="preference-row" key={item}><span>{item}<small>{i===2?'Optional marketing':'Recommended'}</small></span><input type="checkbox" defaultChecked={i<2}/></label>)}<hr/><h3>Active session</h3><div className="session-row"><div><strong>Current browser</strong><small>Olongapo City · Now</small></div><button>Revoke others</button></div><button className="button secondary full">Change password</button></aside></div></div>
}

function VendorPortal() {
  const [tab, setTab] = useState('Overview')
  const [accepted, setAccepted] = useState(false)
  const [storeOpen, setStoreOpen] = useState(true)
  const [productAdded, setProductAdded] = useState(false)
  const stats = [['New orders', accepted ? '2' : '3', 'Needs attention'], ['Preparing', accepted ? '5' : '4', 'In progress'], ['Ready', '2', 'For rider pickup'], ['Today’s sales', '₱8,420', '12 accepted']]
  return <PortalShell portal="Vendor Centre" nav={['Overview', 'Orders', 'Products', 'Store', 'Payouts', 'Onboarding', 'Settings']} active={tab} onNav={setTab}>
    <div className="portal-heading"><div><span className="eyebrow">Mila’s Bakehouse · Verified sample shop</span><h1>{tab === 'Overview' ? 'Good afternoon, Mila' : tab}</h1><p>{tab === 'Overview' ? 'Your store is accepting up to 4 more orders this hour.' : `Manage your ${tab.toLowerCase()} and keep buyers updated.`}</p></div><button className={`store-toggle ${!storeOpen ? 'closed' : ''}`} onClick={() => setStoreOpen(!storeOpen)}><i /> {storeOpen ? 'Store open' : 'Store paused'}</button></div>
    {tab === 'Overview' && <><div className="stat-grid">{stats.map(([label, value, note]) => <div className="stat-card" key={label}><span>{label}</span><strong>{value}</strong><small>{note}</small></div>)}</div><div className="portal-grid"><VendorOrderInbox accepted={accepted} setAccepted={setAccepted} /><PayoutSnapshot /></div></>}
    {tab === 'Orders' && <VendorOrders accepted={accepted} setAccepted={setAccepted} />}
    {tab === 'Products' && <VendorProducts added={productAdded} setAdded={setProductAdded} />}
    {tab === 'Store' && <VendorStore storeOpen={storeOpen} setStoreOpen={setStoreOpen} />}
    {tab === 'Payouts' && <VendorPayouts />}
    {tab === 'Onboarding' && <VendorOnboarding />}
    {tab === 'Settings' && <VendorSettings />}
  </PortalShell>
}

function VendorOrderInbox({ accepted, setAccepted }: { accepted: boolean; setAccepted: (value: boolean) => void }) {
  return <section className="data-card"><div className="card-heading"><div><span className="eyebrow">Order inbox</span><h2>Needs action</h2></div><span className="count-badge">{accepted ? 2 : 3}</span></div><div className="new-order"><div className="order-row"><div><span className="status-pill urgent">{accepted ? 'Accepted' : '04:18 to respond'}</span><h3>ZP-240120 · Mini celebration cake</h3><p>Pickup target 1:50 PM · Cash due ₱610</p></div><strong>₱520</strong></div><div className="order-actions"><button className="button secondary">Reject with reason</button><button className="button" onClick={() => setAccepted(true)}>{accepted ? 'Start preparing' : 'Accept order'}</button></div></div>{orders.slice(0, 2).map(order => <div className="table-row" key={order.id}><div><strong>{order.id}</strong><span>{order.item}</span></div><span>{order.window}</span><span className="status-pill">{order.status}</span></div>)}</section>
}

function PayoutSnapshot() {
  return <section className="data-card"><div className="card-heading"><div><span className="eyebrow">This week</span><h2>Payout snapshot</h2></div></div><div className="big-number">₱18,650<small>Eligible after rider cash remittance</small></div><div className="mini-bars">{[58,74,42,88,68,92,54].map((n,i) => <i style={{height:`${n}%`}} key={i} />)}</div><div className="payout-note"><CheckIcon /><span>Next simulated statement: Friday</span></div></section>
}

function VendorOrders({ accepted, setAccepted }: { accepted: boolean; setAccepted: (value: boolean) => void }) {
  const [filter, setFilter] = useState('All')
  const [advanced, setAdvanced] = useState(false)
  const rows = [{...orders[0], status: accepted ? 'Preparing' : 'New'}, ...orders.slice(1)]
  return <><div className="workspace-toolbar"><div className="segmented">{['All','New','Preparing','Ready','Completed'].map(item => <button className={filter===item?'active':''} onClick={() => setFilter(item)} key={item}>{item}</button>)}</div><input className="search-input" placeholder="Search order reference…" /></div><section className="data-card"><div className="responsive-table vendor-order-table"><div className="table-head vendor-cols"><span>Order</span><span>Delivery</span><span>Total</span><span>Status</span><span>Action</span></div>{rows.filter(row => filter==='All' || row.status.includes(filter)).map((row, i) => <div className="table-row vendor-cols" key={row.id}><div><strong>{row.id}</strong><span>{row.item}</span></div><span>{row.window}</span><strong>{peso(row.total)}</strong><span className={`status-pill ${row.status==='New'?'urgent':''}`}>{row.status}</span><button className="row-action" onClick={() => i===0 ? setAccepted(true) : setAdvanced(!advanced)}>{i===0&&!accepted?'Accept':'Update status'}</button></div>)}</div></section>{advanced && <div className="action-drawer"><div><span className="eyebrow">Update fulfillment</span><h2>ZP-240117</h2><p>Move this order to the next stage only when the gift is actually ready.</p></div><div className="drawer-actions"><button className="button secondary" onClick={() => setAdvanced(false)}>Cancel</button><button className="button" onClick={() => setAdvanced(false)}>Mark ready for pickup</button></div></div>}</>
}

function VendorProducts({ added, setAdded }: { added: boolean; setAdded: (value: boolean) => void }) {
  const [editing, setEditing] = useState(false)
  const products = [...gifts.filter(g => g.shop === 'Mila’s Bakehouse'), ...(added ? [{...gifts[3], id:'new', name:'Birthday Bento Box', shop:'Mila’s Bakehouse', price:450, category:'Cakes', prep:'90 min'}] : [])]
  return <><div className="workspace-toolbar"><div className="segmented"><button className="active">Active 12</button><button>Out of stock 2</button><button>Archived 4</button></div><button className="button" onClick={() => setEditing(true)}>Add product</button></div><div className="product-admin-grid">{products.map(product => <article className="product-admin-card" key={product.id}><div className={`product-thumb ${product.tone}`}><div className="gift-shape"><span /></div></div><div><span>{product.category}</span><h3>{product.name}</h3><p>{product.prep} · In stock</p><strong>{peso(product.price)}</strong></div><button onClick={() => setEditing(true)}>Edit</button></article>)}</div>{editing && <div className="action-drawer product-drawer"><div><span className="eyebrow">{added?'Edit':'New'} catalog item</span><h2>Product details</h2><div className="drawer-form"><label className="field-label">Product name<input defaultValue={added?'Birthday Bento Box':''} placeholder="e.g. Birthday Bento Box" /></label><label className="field-label">Price<input type="number" defaultValue={450} /></label><label className="field-label">Preparation time<select><option>90 minutes</option><option>2 hours</option></select></label><label className="field-label">Availability<select><option>In stock</option><option>Out of stock</option></select></label></div></div><div className="drawer-actions"><button className="button secondary" onClick={() => setEditing(false)}>Cancel</button><button className="button" onClick={() => { setAdded(true); setEditing(false) }}>Save product</button></div></div>}</>
}

function VendorStore({ storeOpen, setStoreOpen }: { storeOpen: boolean; setStoreOpen: (value: boolean) => void }) {
  return <div className="settings-layout"><section className="data-card settings-form"><span className="eyebrow">Store profile</span><h2>Public information</h2><div className="form-grid"><label className="field-label">Shop name<input defaultValue="Mila’s Bakehouse" /></label><label className="field-label">Phone<input defaultValue="+63 917 ••• 6612" /></label><label className="field-label full">Description<textarea defaultValue="Celebration cakes and pastries baked in small batches in Olongapo City." /></label><label className="field-label full">Address<input defaultValue="Rizal Avenue, East Bajac-Bajac, Olongapo City" /></label><label className="field-label">Weekday hours<input defaultValue="8:00 AM – 7:00 PM" /></label><label className="field-label">Orders per hour<input type="number" defaultValue="8" /></label></div><button className="button">Save store profile</button></section><aside className="data-card store-preview"><span className="eyebrow">Operations</span><h2>Store availability</h2><div className={`availability-card ${storeOpen?'':'paused'}`}><i /><div><strong>{storeOpen?'Open for orders':'Temporarily paused'}</strong><span>{storeOpen?'4 slots available this hour':'Buyers cannot place new orders'}</span></div></div><button className="button secondary full" onClick={() => setStoreOpen(!storeOpen)}>{storeOpen?'Pause store':'Reopen store'}</button><hr/><h3>Verification</h3><div className="document-row"><CheckIcon/><span><strong>Barangay clearance</strong><small>Approved Nov 21, 2026</small></span></div><div className="document-row"><CheckIcon/><span><strong>Food safety attestation</strong><small>Valid until Aug 2027</small></span></div></aside></div>
}

function VendorPayouts() {
  return <><div className="stat-grid"><div className="stat-card"><span>Eligible payout</span><strong>₱18,650</strong><small>After remitted COD</small></div><div className="stat-card"><span>Pending remittance</span><strong>₱4,280</strong><small>3 rider collections</small></div><div className="stat-card"><span>Commission</span><strong>₱2,144</strong><small>12% demo rate</small></div><div className="stat-card"><span>Next statement</span><strong>Dec 5</strong><small>Twice-weekly schedule</small></div></div><section className="data-card"><div className="card-heading"><div><span className="eyebrow">Statements</span><h2>Payout history</h2></div><button className="row-action">Export CSV</button></div><div className="responsive-table"><div className="table-head payout-cols"><span>Statement</span><span>Period</span><span>Orders</span><span>Deductions</span><span>Net payout</span><span>Status</span></div>{[['ST-1205','Dec 1–4','18','₱2,144','₱18,650','Scheduled'],['ST-1128','Nov 24–27','21','₱2,460','₱20,180','Transferred'],['ST-1121','Nov 17–20','16','₱1,838','₱15,410','Transferred']].map(row => <div className="table-row payout-cols" key={row[0]}>{row.map((cell,i) => i===0?<strong key={cell}>{cell}</strong>:<span key={cell+i}>{cell}</span>)}</div>)}</div><p className="table-disclaimer">Outbound transfer statuses are simulated. No money movement occurs in this frontend.</p></section></>
}

function VendorOnboarding() {
  return <div className="settings-layout"><section className="data-card"><span className="eyebrow">Application status</span><h2>Shop approved</h2><div className="onboarding-progress">{['Business details','Shop location','Documents','Catalog review','Approved'].map((item,i) => <div className="done" key={item}><i><CheckIcon/></i><span><strong>{item}</strong><small>{i===4?'Approved Nov 21, 2026':'Complete'}</small></span></div>)}</div></section><aside className="data-card"><span className="eyebrow">Need help?</span><h2>Vendor support</h2><p className="muted-copy">Review onboarding requirements in English or Filipino. Support actions are simulated.</p><button className="button secondary full">Open requirements</button><button className="plain-link auth-center">Makipag-ugnayan sa suporta</button></aside></div>
}

function VendorSettings() {
  const [saved, setSaved] = useState(false)
  return <div className="settings-layout"><section className="data-card"><span className="eyebrow">Notifications</span><h2>Order alerts</h2>{['New order alert','Acceptance timer warning','Rider pickup update','Payout statement ready'].map(item => <label className="preference-row" key={item}><span>{item}<small>Push and web notification</small></span><input type="checkbox" defaultChecked/></label>)}<button className="button" onClick={() => setSaved(true)}>{saved?'Preferences saved':'Save preferences'}</button></section><aside className="data-card"><span className="eyebrow">Staff access</span><h2>Team members</h2><div className="session-row"><div><strong>Mila Ramos</strong><small>Owner · Full access</small></div><span className="status-pill">Active</span></div><div className="session-row"><div><strong>Joana M.</strong><small>Staff · Orders only</small></div><button>Edit</button></div><button className="button secondary full">Invite staff member</button></aside></div>
}

function RiderPortal() {
  const [tab, setTab] = useState('Home')
  const [online, setOnline] = useState(true)
  const [job, setJob] = useState(false)
  return <PortalShell portal="Rider" nav={['Home', 'Jobs', 'Cash', 'History', 'Profile']} mobile active={tab} onNav={setTab}><div className="rider-wrap"><div className="rider-head"><div><span className="eyebrow">Marco Dela Cruz · Verified rider</span><h1>{tab === 'Home' ? 'Ready, Marco?' : tab}</h1><p>{tab === 'Home' ? (online ? 'You’re online near East Bajac-Bajac.' : 'Go online when you are ready for offers.') : `Your ${tab.toLowerCase()} information and demo activity.`}</p></div>{tab === 'Home' && <button className={`online-toggle ${online ? 'on' : ''}`} onClick={() => setOnline(!online)}><i />{online ? 'Online' : 'Offline'}</button>}</div>{tab === 'Home' && <RiderHome online={online} job={job} setJob={setJob} setTab={setTab} />}{tab === 'Jobs' && <RiderJobs job={job} setJob={setJob} />}{tab === 'Cash' && <RiderCash />}{tab === 'History' && <RiderHistory />}{tab === 'Profile' && <RiderProfile />}</div></PortalShell>
}

function RiderHome({ online, job, setJob, setTab }: { online: boolean; job: boolean; setJob: (value: boolean) => void; setTab: (value: string) => void }) {
  return <><div className="rider-stats"><div><span>Jobs today</span><strong>4</strong></div><div><span>Earnings est.</span><strong>₱420</strong></div><div><span>Cash held</span><strong>₱1,080</strong><small>₱5,000 demo cap</small></div></div>{!online && <section className="offline-card"><strong>You’re currently offline</strong><p>Go online to receive job offers. Active jobs and cash records remain available.</p></section>}{online && !job && <JobOffer onAccept={() => setJob(true)} />}{job && <ActiveRiderJob />}<div className="cash-alert"><div><span>End-of-shift cash</span><strong>₱1,080 pending remittance</strong></div><button onClick={() => setTab('Cash')}>View cash ledger</button></div></>
}

function JobOffer({ onAccept }: { onAccept: () => void }) {
  const [declined, setDeclined] = useState(false)
  if (declined) return <section className="offline-card"><strong>Offer declined safely</strong><p>There is no penalty. We’ll show another suitable offer when available.</p><button className="plain-link" onClick={() => setDeclined(false)}>Show sample offer again</button></section>
  return <section className="offer-card"><div className="offer-top"><span className="live-dot">New job offer</span><strong>00:38</strong></div><h2>Mila’s Bakehouse to West Bajac-Bajac</h2><div className="route-list"><div><i>1</i><span><small>Pickup · 1.8 km</small><strong>Mila’s Bakehouse</strong></span></div><div><i>2</i><span><small>Drop-off · 3.1 km</small><strong>Rizal Avenue, near city hall</strong></span></div></div><div className="offer-facts"><span><small>Delivery window</small><strong>2:30–3:30 PM</strong></span><span><small>Your pay</small><strong>₱105</strong></span><span><small>Cash to collect</small><strong>₱610</strong></span></div><div className="offer-actions"><button className="button secondary" onClick={() => setDeclined(true)}>Decline</button><button className="button" onClick={onAccept}>Accept job</button></div><p className="safe-note">Declining an unsafe job has no penalty.</p></section>
}

function ActiveRiderJob() {
  const [stage, setStage] = useState(0)
  const stages = ['Go to pickup','Confirm pickup','Deliver gift','Collect cash','Complete']
  return <section className="offer-card active-job"><div className="offer-top"><span className="status-pill">Active job</span><strong>ZP-240117</strong></div><h2>{stage < 2 ? 'Mila’s Bakehouse' : 'Rizal Avenue drop-off'}</h2><p>{stage === 0 ? 'Order is ready. Confirm the order code before pickup.' : stage === 1 ? 'You arrived. Check packaging and confirm pickup.' : stage === 2 ? 'Deliver within the 2:30–3:30 PM window.' : stage === 3 ? 'Collect exactly ₱610 in cash from the buyer.' : 'Proof and cash have been recorded in this demo.'}</p><div className="job-progress">{stages.map((label,i) => <span className={i<=stage?'done':''} key={label}><i>{i<stage?<CheckIcon/>:i+1}</i><small>{label}</small></span>)}</div>{stage < 4 ? <button className="button full" onClick={() => setStage(stage+1)}>{stages[stage+1]}</button> : <div className="completion-banner"><CheckIcon/><span><strong>Job complete</strong><small>₱610 added to your rider cash balance.</small></span></div>}</section>
}

function RiderJobs({ job, setJob }: { job: boolean; setJob: (value: boolean) => void }) {
  return <>{job ? <ActiveRiderJob /> : <JobOffer onAccept={() => setJob(true)} />}<section className="data-card rider-queue"><div className="card-heading"><div><span className="eyebrow">Upcoming</span><h2>Available nearby jobs</h2></div><span className="status-pill">2 offers</span></div>{[['Harbor Blooms','Kalaklan','3.2 km','₱95'],['Subic Cacao Co.','Barretto','5.8 km','₱140']].map(row => <div className="rider-job-row" key={row[0]}><span className="route-dot" /><div><strong>{row[0]} → {row[1]}</strong><small>{row[2]} · Offer details shown before acceptance</small></div><b>{row[3]}</b></div>)}</section></>
}

function RiderCash() {
  const [submitted, setSubmitted] = useState(false)
  return <><div className="cash-balance-card"><span>Cash currently held</span><strong>₱1,080</strong><div><span>Demo carry limit</span><b>₱5,000</b></div><div className="cash-meter"><i /></div><small>22% of configurable pilot limit</small></div><section className="data-card"><div className="card-heading"><div><span className="eyebrow">Collection ledger</span><h2>Today’s cash</h2></div><span className="status-pill">Balanced</span></div>{[['ZP-240117','Buyer at drop-off','₱610','Collected'],['ZP-240116','Recipient','₱470','Collected']].map(row => <div className="cash-row" key={row[0]}><div><strong>{row[0]}</strong><small>{row[1]}</small></div><b>{row[2]}</b><span>{row[3]}</span></div>)}<div className="remit-box"><div><strong>End-of-shift remittance</strong><p>Submit a simulated handover reference for operations review.</p></div><button className="button" disabled={submitted} onClick={() => setSubmitted(true)}>{submitted?'Submitted for review':'Submit remittance'}</button></div></section></>
}

function RiderHistory() {
  return <section className="data-card"><div className="card-heading"><div><span className="eyebrow">Past 30 days</span><h2>Completed jobs</h2></div><button className="row-action">Filter</button></div>{[['ZP-240115','Mila’s Bakehouse → Gordon Heights','Nov 28 · 3:14 PM','₱110'],['ZP-240109','Harbor Blooms → Barretto','Nov 27 · 5:42 PM','₱135'],['ZP-240103','Subic Cacao → East Bajac-Bajac','Nov 26 · 11:18 AM','₱95']].map(row => <div className="history-row" key={row[0]}><span className="success-mini"><CheckIcon/></span><div><strong>{row[0]}</strong><p>{row[1]}</p><small>{row[2]}</small></div><b>{row[3]}</b></div>)}</section>
}

function RiderProfile() {
  const [saved, setSaved] = useState(false)
  return <div className="settings-layout rider-profile"><section className="data-card settings-form"><span className="eyebrow">Personal details</span><h2>Rider profile</h2><div className="form-grid"><label className="field-label">Full name<input defaultValue="Marco Dela Cruz" /></label><label className="field-label">Mobile<input defaultValue="+63 917 ••• 7834" /></label><label className="field-label">Vehicle<input defaultValue="Honda Click 125i" /></label><label className="field-label">Plate number<input defaultValue="123 •••" /></label><label className="field-label full">Emergency contact<input defaultValue="Maria Dela Cruz · +63 9•• ••• 1120" /></label></div><button className="button" onClick={() => setSaved(true)}>{saved?'Saved':'Save changes'}</button></section><aside className="data-card"><span className="eyebrow">Verification</span><h2>Documents</h2>{[['Driver’s license','Verified · expires Jun 2028'],['Motorcycle registration','Verified · expires Feb 2027'],['Government ID','Verified Nov 2026']].map(row => <div className="document-row" key={row[0]}><CheckIcon/><span><strong>{row[0]}</strong><small>{row[1]}</small></span></div>)}<button className="button secondary full">Safety & support</button></aside></div>
}

function AdminPortal() {
  const [tab, setTab] = useState('Overview')
  const lateOrders = orders.filter(o => o.status !== 'Delivered')
  const nav = ['Overview', 'Live dispatch', 'Orders', 'Vendors', 'Riders', 'Customers', 'Cash & settlements', 'Intelligence', 'Service zones', 'Configuration', 'Notifications', 'Audit logs']
  return <PortalShell portal="ZIPPO Ops" nav={nav} active={tab} onNav={setTab}><div className="admin-head"><div><span className="eyebrow">Operations demo · Mock data</span><h1>{tab}</h1><p>Wednesday, Dec 3 · 1:42 PM Asia/Manila</p></div><div className="admin-actions"><button className="button secondary">Export view</button><button className="button">Create ops note</button></div></div>
    {tab === 'Overview' && <AdminOverview lateOrders={lateOrders} setTab={setTab} />}
    {tab === 'Live dispatch' && <DispatchBoard />}
    {tab === 'Orders' && <AdminOrders />}
    {tab === 'Vendors' && <AdminVendors />}
    {tab === 'Riders' && <AdminRiders />}
    {tab === 'Customers' && <AdminCustomers />}
    {tab === 'Cash & settlements' && <CashBoard />}
    {tab === 'Intelligence' && <IntelligenceBoard />}
    {tab === 'Service zones' && <AdminZones />}
    {tab === 'Configuration' && <AdminConfiguration />}
    {tab === 'Notifications' && <AdminNotifications />}
    {tab === 'Audit logs' && <AdminAudit />}
  </PortalShell>
}

function AdminCustomers() {
  const [blocked, setBlocked] = useState<string[]>([])
  const customers = [['Mika Santos','+63 917 ••• 2048','8 orders','0 strikes','₱1,500'],['Jerome Cruz','+63 918 ••• 7781','4 orders','0 strikes','₱1,500'],['Ana Reyes','+63 905 ••• 4320','6 orders','1 strike','₱1,000'],['Rowena Lim','+63 917 ••• 1198','12 orders','0 strikes','₱2,500']]
  return <section className="data-card"><div className="card-heading"><div><span className="eyebrow">COD support</span><h2>Customer accounts</h2></div><input className="search-input" placeholder="Search customer…" /></div><div className="responsive-table"><div className="table-head vendor-review-cols"><span>Customer</span><span>Verified phone</span><span>History</span><span>COD record</span><span>Limit</span><span></span></div>{customers.map(row => <div className="table-row vendor-review-cols" key={row[0]}><strong>{row[0]}</strong><span>{row[1]}</span><span>{row[2]}</span><span>{row[3]}</span><strong>{row[4]}</strong><button className="row-action" onClick={() => setBlocked(blocked.includes(row[0])?blocked.filter(x=>x!==row[0]):[...blocked,row[0]])}>{blocked.includes(row[0])?'Unblock':'Review'}</button></div>)}</div></section>
}

function AdminZones() {
  const [zone, setZone] = useState('Central Olongapo')
  return <div className="dispatch-layout"><section className="data-card"><div className="card-heading"><div><span className="eyebrow">Mock service map</span><h2>{zone}</h2></div><span className="status-pill">No real routability</span></div><div className="map-mock dispatch-map"><div className="zone-shape"/><div className="road one"/><div className="road two"/><span className="map-pin vendor">Z</span><div className="map-badge">Illustrative service boundary</div></div></section><aside className="data-card"><span className="eyebrow">Zone controls</span><h2>Fee bands</h2>{['Central Olongapo','Barretto & Kalaklan','Outer pilot area'].map((item,i) => <button className={`zone-row ${zone===item?'active':''}`} onClick={() => setZone(item)} key={item}><span><strong>{item}</strong><small>{i===0?'₱60 base fee':i===1?'₱80 base fee':'Request only'}</small></span><b>{zone===item?'Selected':'View'}</b></button>)}<button className="button full">Save zone version</button></aside></div>
}

function AdminNotifications() {
  const [sent, setSent] = useState(false)
  return <div className="settings-layout"><section className="data-card"><span className="eyebrow">Message center</span><h2>Send a demo notification</h2><label className="field-label">Audience<select><option>All online riders</option><option>Active vendors</option><option>Customer on order</option></select></label><label className="field-label">Message<textarea placeholder="Write an operational update…" /></label><button className="button" onClick={() => setSent(true)}>{sent?'Queued for demo delivery':'Review and queue'}</button></section><aside className="data-card"><span className="eyebrow">Delivery health</span><h2>Recent messages</h2>{[['Vendor order alert','Delivered','1:34 PM'],['Late-risk customer update','Retrying','1:29 PM'],['Rider offer ZP-240116','Delivered','1:24 PM']].map(row => <div className="notification-row" key={row[0]}><div><strong>{row[0]}</strong><small>{row[2]}</small></div><span className={`status-pill ${row[1]==='Retrying'?'urgent':''}`}>{row[1]}</span></div>)}</aside></div>
}

function AdminOverview({ lateOrders, setTab }: { lateOrders: typeof orders; setTab: (value: string) => void }) {
  return <><div className="stat-grid admin"><div className="stat-card"><span>Orders today</span><strong>42</strong><small>+12% vs last Wed</small></div><div className="stat-card"><span>Active deliveries</span><strong>8</strong><small>2 at late risk</small></div><div className="stat-card"><span>On-time rate</span><strong>94.6%</strong><small>Above pilot target</small></div><div className="stat-card"><span>Cash held</span><strong>₱18,240</strong><small>Across 7 riders</small></div></div><div className="portal-grid admin-grid"><section className="data-card"><div className="card-heading"><div><span className="eyebrow">Mock network</span><h2>Delivery activity</h2></div><button onClick={() => setTab('Live dispatch')}>Open dispatch</button></div><div className="map-mock admin-map"><div className="road one" /><div className="road two" /><div className="road three" />{['R1','R2','V','D'].map((p, i) => <span style={{left:`${22+i*18}%`,top:`${25+(i%2)*35}%`}} className="map-pin" key={p}>{p}</span>)}<div className="map-badge">Simulated locations</div></div></section><section className="data-card"><div className="card-heading"><div><span className="eyebrow">Needs attention</span><h2>Late-risk queue</h2></div><span className="count-badge">2</span></div>{lateOrders.slice(0,3).map((order,i) => <div className="alert-row" key={order.id}><i className={i===0?'critical':''}/><div><strong>{order.id} · {order.status}</strong><span>{order.vendor} · {order.window}</span></div><button onClick={() => setTab('Orders')}>Inspect</button></div>)}</section></div><section className="data-card orders-table"><div className="card-heading"><div><span className="eyebrow">Order operations</span><h2>Recent orders</h2></div><button className="row-action" onClick={() => setTab('Orders')}>View all orders</button></div><AdminOrderTable /></section></>
}

function AdminOrderTable({ onSelect }: { onSelect?: (id: string) => void }) {
  return <div className="responsive-table"><div className="table-head six"><span>Order</span><span>Buyer</span><span>Vendor</span><span>Fulfillment</span><span>Cash</span><span>Total</span></div>{orders.map(order => <button className="table-row six clickable" onClick={() => onSelect?.(order.id)} key={order.id}><strong>{order.id}</strong><span>{order.buyer}</span><span>{order.vendor}</span><span className="status-pill">{order.status}</span><span>{order.cash}</span><strong>{peso(order.total)}</strong></button>)}</div>
}

function AdminOrders() {
  const [selected, setSelected] = useState<string | null>(null)
  const [filter, setFilter] = useState('All')
  const order = orders.find(item => item.id === selected)
  return <><div className="workspace-toolbar"><div className="segmented">{['All','Active','Late risk','Delivered','Cancelled'].map(item => <button className={filter===item?'active':''} onClick={() => setFilter(item)} key={item}>{item}</button>)}</div><input className="search-input" placeholder="Search order, buyer, vendor…" /></div><section className="data-card"><AdminOrderTable onSelect={setSelected}/></section>{order && <div className="action-drawer detail-drawer"><div><span className="eyebrow">Order detail</span><h2>{order.id}</h2><div className="detail-grid"><span><small>Buyer</small><strong>{order.buyer}</strong></span><span><small>Vendor</small><strong>{order.vendor}</strong></span><span><small>Fulfillment</small><strong>{order.status}</strong></span><span><small>Cash</small><strong>{order.cash}</strong></span><span><small>Window</small><strong>{order.window}</strong></span><span><small>Exact total</small><strong>{peso(order.total)}</strong></span></div><h3>Immutable event history</h3><div className="event-list"><p><i/>1:08 PM · Vendor accepted order</p><p><i/>1:12 PM · Preparation started</p><p><i/>1:24 PM · Dispatch feasibility checked</p></div></div><div className="drawer-actions"><button className="button secondary" onClick={() => setSelected(null)}>Close</button><button className="button">Add support note</button></div></div>}</>
}

function AdminVendors() {
  const [selected, setSelected] = useState<string | null>(null)
  const [approved, setApproved] = useState<string[]>([])
  const vendors = [['Harbor Blooms','Flowers','East Bajac-Bajac','Pending review','8 products'],['Mila’s Bakehouse','Bakery','West Bajac-Bajac','Approved','12 products'],['Subic Cacao Co.','Chocolates','Kalaklan','Pending review','6 products'],['Sunday Studio','Gift sets','Barretto','Approved','9 products']]
  return <><div className="queue-summary"><div><span className="queue-icon">2</span><div><strong>Two vendors need document review</strong><p>Review business identity, address, and permits before approval.</p></div></div><button className="button secondary">Review oldest first</button></div><section className="data-card"><div className="card-heading"><div><span className="eyebrow">Marketplace</span><h2>Vendor directory</h2></div><input className="search-input" placeholder="Search shop…" /></div><div className="responsive-table"><div className="table-head vendor-review-cols"><span>Shop</span><span>Category</span><span>Area</span><span>Catalog</span><span>Status</span><span></span></div>{vendors.map(row => <button className="table-row vendor-review-cols clickable" onClick={() => setSelected(row[0])} key={row[0]}><strong>{row[0]}</strong><span>{row[1]}</span><span>{row[2]}</span><span>{row[4]}</span><span className={`status-pill ${row[3].includes('Pending')?'urgent':''}`}>{approved.includes(row[0])?'Approved':row[3]}</span><b>Review</b></button>)}</div></section>{selected && <ReviewDrawer type="vendor" name={selected} onClose={() => setSelected(null)} onApprove={() => { setApproved([...approved,selected]); setSelected(null) }}/>}</>
}

function AdminRiders() {
  const [selected, setSelected] = useState<string | null>(null)
  const riders = [['Marco Dela Cruz','Online','4 active','₱1,080','Verified'],['Paolo Reyes','On delivery','2 active','₱2,340','Verified'],['Jun Santos','Offline','0 active','₱0','Pending docs'],['Arnel Bautista','Online','1 active','₱4,680','Cash limit']]
  return <><div className="stat-grid admin"><div className="stat-card"><span>Online now</span><strong>12</strong><small>8 available</small></div><div className="stat-card"><span>On delivery</span><strong>4</strong><small>2 near window end</small></div><div className="stat-card"><span>Pending review</span><strong>3</strong><small>Documents incomplete</small></div><div className="stat-card"><span>Cash-limit alerts</span><strong>1</strong><small>Remittance required</small></div></div><section className="data-card"><div className="card-heading"><div><span className="eyebrow">Fleet</span><h2>Rider availability</h2></div><input className="search-input" placeholder="Search rider…" /></div><div className="responsive-table"><div className="table-head rider-review-cols"><span>Rider</span><span>Shift</span><span>Jobs</span><span>Cash held</span><span>Verification</span><span></span></div>{riders.map(row => <button className="table-row rider-review-cols clickable" onClick={() => setSelected(row[0])} key={row[0]}><strong>{row[0]}</strong><span>{row[1]}</span><span>{row[2]}</span><strong>{row[3]}</strong><span className={`status-pill ${row[4]!=='Verified'?'urgent':''}`}>{row[4]}</span><b>Inspect</b></button>)}</div></section>{selected && <ReviewDrawer type="rider" name={selected} onClose={() => setSelected(null)} onApprove={() => setSelected(null)}/>}</>
}

function ReviewDrawer({ type, name, onClose, onApprove }: { type: 'vendor'|'rider'; name: string; onClose: () => void; onApprove: () => void }) {
  const [reason, setReason] = useState('')
  return <div className="action-drawer detail-drawer"><div><span className="eyebrow">{type} verification</span><h2>{name}</h2><p>Sample documents are masked and shown for interface review only.</p><div className="document-grid">{(type==='vendor'?['Business identity','Barangay clearance','Shop address','Owner ID']:['Driver’s license','Vehicle registration','Government ID','Safety orientation']).map(item => <div className="document-tile" key={item}><CheckIcon/><span><strong>{item}</strong><small>Document preview available</small></span><button>View</button></div>)}</div><label className="field-label">Review note<textarea value={reason} onChange={e => setReason(e.target.value)} placeholder="Required for rejection or suspension" /></label></div><div className="drawer-actions"><button className="button secondary" onClick={onClose}>Close</button><button className="button secondary">Reject</button><button className="button" onClick={onApprove}>Approve {type}</button></div></div>
}

function AdminConfiguration() {
  const [saved, setSaved] = useState(false)
  return <div className="settings-layout"><section className="data-card settings-form"><span className="eyebrow">Versioned configuration</span><h2>Marketplace controls</h2><div className="form-grid"><label className="field-label">Vendor commission (%)<input type="number" defaultValue="12" /></label><label className="field-label">Service fee (PHP)<input type="number" defaultValue="15" /></label><label className="field-label">Rider offer timeout (seconds)<input type="number" defaultValue="45" /></label><label className="field-label">Rider cash limit (PHP)<input type="number" defaultValue="5000" /></label><label className="field-label">New buyer COD limit<input type="number" defaultValue="1500" /></label><label className="field-label">M2 exploration rate (%)<input type="number" defaultValue="10" /></label></div><button className="button" onClick={() => setSaved(true)}>{saved?'Configuration saved':'Save new version'}</button></section><aside className="data-card"><span className="eyebrow">Version history</span><h2>Recent changes</h2>{[['v1.4','Dec 2 · Ana Ops','Offer timeout 60s → 45s'],['v1.3','Nov 28 · Super Admin','COD cap ₱1,200 → ₱1,500'],['v1.2','Nov 24 · Ana Ops','Service fee ₱10 → ₱15']].map(row => <div className="config-version" key={row[0]}><strong>{row[0]}</strong><div><span>{row[1]}</span><small>{row[2]}</small></div></div>)}</aside></div>
}

function AdminAudit() {
  const [filter, setFilter] = useState('All events')
  const events = [['1:38 PM','Ana Ops','order.reassign','ZP-240116','Rider changed after late-risk alert'],['1:24 PM','System','dispatch.quote','ZP-240118','Three feasible riders returned'],['12:52 PM','Miguel Admin','vendor.approve','Harbor Blooms','Documents verified'],['11:40 AM','System','cash.reconcile','REM-882','Variance ₱0; batch closed']]
  return <><div className="workspace-toolbar"><select className="search-input" value={filter} onChange={e => setFilter(e.target.value)}><option>All events</option><option>Admin actions</option><option>System events</option><option>Financial events</option></select><input className="search-input" placeholder="Search actor, action, reference…" /></div><section className="data-card"><div className="card-heading"><div><span className="eyebrow">Read-only</span><h2>Audit event stream</h2></div><span className="status-pill">Append-only demo</span></div><div className="audit-list">{events.map(row => <div className="audit-event" key={row[0]+row[2]}><span>{row[0]}</span><div><strong>{row[2]}</strong><small>{row[1]} · {row[3]}</small></div><p>{row[4]}</p><button>View changes</button></div>)}</div></section></>
}

function DispatchBoard() {
  return <div className="dispatch-layout"><section className="data-card"><div className="card-heading"><div><span className="eyebrow">Olongapo service zone</span><h2>Dispatch map</h2></div><span className="status-pill">12 riders online</span></div><div className="map-mock dispatch-map"><div className="road one" /><div className="road two" /><div className="road three" />{['R','R','V','D','R','V'].map((p, i) => <span style={{ left: `${12 + i * 14}%`, top: `${20 + (i % 3) * 24}%` }} className="map-pin" key={i}>{p}</span>)}<div className="map-badge">Mock GPS · Not live tracking</div></div></section><section className="data-card"><span className="eyebrow">Assignment queue</span><h2>Unassigned & late-risk</h2>{orders.slice(0, 3).map((o,i) => <div className="dispatch-item" key={o.id}><span className={`status-pill ${i === 0 ? 'urgent' : ''}`}>{i === 0 ? '9 min slack' : 'Needs rider'}</span><strong>{o.id}</strong><p>{o.vendor} → {o.window}</p><button className="button full">{i === 0 ? 'Reassign rider' : 'Offer to rider'}</button></div>)}</section></div>
}

function CashBoard() {
  return <><div className="stat-grid admin"><div className="stat-card"><span>Collected today</span><strong>₱31,480</strong><small>28 collections</small></div><div className="stat-card"><span>Held by riders</span><strong>₱18,240</strong><small>7 active balances</small></div><div className="stat-card"><span>Remitted</span><strong>₱13,240</strong><small>4 reconciled batches</small></div><div className="stat-card"><span>Variance</span><strong>₱0</strong><small>Ledger balanced</small></div></div><section className="data-card orders-table"><div className="card-heading"><div><span className="eyebrow">Read-only display</span><h2>Double-entry ledger</h2></div><span className="status-pill">Demo only</span></div><div className="table-head"><span>Entry</span><span>Account</span><span>Reference</span><span>Debit</span><span>Credit</span><span>Status</span></div>{[['LE-8801','Rider cash · Marco','ZP-240117','₱610','—','Posted'],['LE-8802','COD clearing','ZP-240117','—','₱610','Posted'],['LE-8799','Vendor payable · Mila','ZP-240115','₱228','—','Eligible']].map(row => <div className="table-row six" key={row[0]}>{row.map((cell,i) => i===0?<strong key={cell}>{cell}</strong>:<span key={cell+i}>{cell}</span>)}</div>)}</section></>
}

function IntelligenceBoard() {
  return <div className="intel-grid">{[['M1 · Filter','24 candidates','Budget-safe and available','112 ms'],['M2 · Recommend','3 final picks','2 vendors · 3 categories','286 ms'],['M3 · Deliver','3 feasible slots','8 eligible riders','341 ms']].map(([title,value,note,time],i) => <section className="data-card" key={title}><span className="module-number">M{i+1}</span><span className="eyebrow">Version 1.4 demo</span><h2>{title}</h2><div className="big-number">{value}</div><p>{note}</p><div className="metric-line"><span>Last run latency</span><strong>{time}</strong></div><div className="metric-line"><span>Budget violations</span><strong className="green">0</strong></div><button className="button secondary full">Inspect latest run</button></section>)}</div>
}

function PortalShell({ portal, nav, children, mobile, active, onNav }: { portal: string; nav: string[]; children: React.ReactNode; mobile?: boolean; active?: string; onNav?: (item: string) => void }) {
  return <div className={`portal-shell ${mobile ? 'mobile-portal' : ''}`}><aside className="portal-side"><div className="side-title"><span>{portal}</span><small>Workspace</small></div><nav>{nav.map((item, i) => <button className={(active ? active === item : i === 0) ? 'active' : ''} onClick={() => onNav?.(item)} key={item}><i><NavIcon index={i} /></i><span>{item}</span></button>)}</nav><div className="demo-note"><strong>Demo workspace</strong><span>Simulated data · No live activity</span></div></aside><div className="portal-main">{children}</div></div>
}

function NavIcon({ index }: { index: number }) {
  const icons = [
    <><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/></>,
    <><path d="M4 6h16M4 12h16M4 18h10"/><circle cx="19" cy="18" r="2"/></>,
    <><path d="M6 3h12v18H6zM9 7h6M9 11h6M9 15h4"/></>,
    <><path d="M3 10 12 3l9 7v10H3zM8 20v-7h8v7"/></>,
    <><circle cx="12" cy="8" r="4"/><path d="M4 21c1-5 4-7 8-7s7 2 8 7"/></>,
    <><path d="M4 7h16v12H4zM7 4h10v3M7 11h10M7 15h6"/></>,
    <><path d="M4 19V9M10 19V4M16 19v-7M22 19H2"/></>,
    <><circle cx="12" cy="12" r="3"/><path d="M19 12a7 7 0 0 0-.1-1l2-1-2-4-2 1a7 7 0 0 0-2-1l-.3-2h-5l-.3 2a7 7 0 0 0-2 1l-2-1-2 4 2 1a7 7 0 0 0 0 2l-2 1 2 4 2-1a7 7 0 0 0 2 1l.3 2h5l.3-2a7 7 0 0 0 2-1l2 1 2-4-2-1c.1-.3.1-.7.1-1Z"/></>,
    <><path d="M5 4h14v16H5zM8 8h8M8 12h8M8 16h5"/></>,
  ]
  return <svg viewBox="0 0 24 24" aria-hidden="true">{icons[index % icons.length]}</svg>
}

function EmptyState({ title, copy, action, onAction }: { title: string; copy: string; action: string; onAction: () => void }) {
  return <div className="empty-state"><div className="empty-mark">Z</div><h1>{title}</h1><p>{copy}</p><button className="button" onClick={onAction}>{action}</button></div>
}
