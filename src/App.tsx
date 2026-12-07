import { useEffect, useMemo, useState } from "react";
import { confirmPasswordReset, createJournal, deleteAccount, deleteJournal, deleteMedia, deleteReview, getCurrentUser, listJournal, listMedia, listReviews, requestPasswordReset, saveReview, signIn, signOut, signUp, uploadMedia, type User, listLibrary, saveLibraryGame, removeLibraryGame} from "./api";
import { getAIRecommendation, type AIRecommendation } from "./api";


import GameSearch from "./GameSearch";
import { gameStatuses, type Game, type GameStatus, type JournalEntry, type MediaItem, type Review } from "./gameTypes";

const formattedDate = new Date().toLocaleDateString('en-GB', {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
});

const images = {
  neon: "https://images.unsplash.com/photo-1672872476232-da16b45c9001?auto=format&fit=crop&w=1200&q=85",
  night: "https://images.unsplash.com/photo-1599060052009-24d6d0b0161c?auto=format&fit=crop&w=900&q=85",
  city: "https://images.unsplash.com/photo-1519608487953-e999c86e7455?auto=format&fit=crop&w=900&q=85",
  tower: "https://images.unsplash.com/photo-1535391879778-3bae11d29a24?auto=format&fit=crop&w=900&q=85",
};
const Icon = ({ name, size = 18 }: { name: string; size?: number }) => {
  const paths: Record<string, React.ReactNode> = {
    home: <><path d="m3 10 9-7 9 7" /><path d="M5 9v11h14V9M9 20v-6h6v6" /></>,
    library: <><path d="M4 4h16v16H4z" /><path d="M8 4v16M8 9h12" /></>,
    compass: <><circle cx="12" cy="12" r="9" /><path d="m15 9-2 4-4 2 2-4z" /></>,
    journal: <><path d="M5 3h12a2 2 0 0 1 2 2v16H7a2 2 0 0 1-2-2z" /><path d="M8 7h7M8 11h7" /></>,
    users: <><path d="M16 20v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" /><circle cx="9" cy="7" r="4" /><path d="M18 11a4 4 0 0 0 0-8M22 20v-2a4 4 0 0 0-3-3.87" /></>,
    search: <><circle cx="11" cy="11" r="7" /><path d="m20 20-4-4" /></>,
    plus: <path d="M12 5v14M5 12h14" />,
    play: <path d="m8 5 11 7-11 7z" />,
    more: <><circle cx="5" cy="12" r="1" fill="currentColor" /><circle cx="12" cy="12" r="1" fill="currentColor" /><circle cx="19" cy="12" r="1" fill="currentColor" /></>,
    clock: <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>,
    star: <path d="m12 3 2.7 5.5 6.1.9-4.4 4.3 1 6.1-5.4-2.9-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z" />,
    share: <><circle cx="18" cy="5" r="2.5" /><circle cx="6" cy="12" r="2.5" /><circle cx="18" cy="19" r="2.5" /><path d="m8.2 10.8 7.6-4.5m-7.6 6.9 7.6 4.5" /></>,
    settings: <><circle cx="12" cy="12" r="3" /><path d="M19 13.5v-3l-2-.6-.7-1.7 1-1.8-2.1-2.1-1.8 1-1.7-.7L11 2H8l-.6 2.6-1.7.7-1.8-1-2.1 2.1 1 1.8-.7 1.7-2 .6v3l2 .6.7 1.7-1 1.8 2.1 2.1 1.8-1 1.7.7L8 22h3l.6-2.6 1.7-.7 1.8 1 2.1-2.1-1-1.8.7-1.7z" /></>,
    logout: <><path d="M10 17l5-5-5-5M15 12H3" /><path d="M14 3h7v18h-7" /></>,
    trash: <><path d="M4 7h16M9 7V4h6v3M7 7l1 14h8l1-14" /></>,
    check: <path d="m5 12 4 4L19 6" />,
    x: <path d="m6 6 12 12M18 6 6 18" />,
    link: <><path d="M10 13a5 5 0 0 0 7.5.5l2-2a5 5 0 0 0-7-7l-1.2 1.2" /><path d="M14 11a5 5 0 0 0-7.5-.5l-2 2a5 5 0 0 0 7 7l1.2-1.2" /></>,
  };
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">{paths[name]}</svg>;
};

function PublicSite({ page, onNavigate }: { page: "main" | "about"; onNavigate: (page: "main" | "about" | "signin") => void }) {
  return <div className="public-site">
    <header className="public-header">
      <button className="brand public-brand" onClick={() => onNavigate("main")}><span>ℑ</span>Inventory</button>
      <nav className="public-nav"><button className={page === "main" ? "active" : ""} onClick={() => onNavigate("main")}>Home</button><button className={page === "about" ? "active" : ""} onClick={() => onNavigate("about")}>About</button></nav>
      <button className="public-signin" onClick={() => onNavigate("signin")}>Sign in <span>→</span></button>
    </header>
    {page === "main" ? <main className="landing-main">
      <section className="landing-hero">
        <div className="landing-glow" />
        <div className="landing-copy">
          <p className="eyebrow">YOUR GAMES. YOUR STORY.</p>
          <h1>Never lose track<br />of your <em>next world.</em></h1>
          <p>Inventory is the home for every game you've played, loved, paused, or can't wait to begin.</p>
          <div className="landing-actions"><button className="primary" onClick={() => onNavigate("signin")}>Enter Inventory <span>→</span></button><button className="landing-secondary" onClick={() => onNavigate("about")}>Why we built it</button></div>
          <div className="landing-proof"><div className="proof-avatars"><span>AM</span><span>SK</span><span>JR</span></div><p><b>Built for players,</b><br />not algorithms.</p></div>
        </div>
        <div className="landing-visual">
          <div className="orbit orbit-one" /><div className="orbit orbit-two" />
          <article className="landing-game-card card-back"><img src={images.night} alt="Neon city artwork" /><span>YOUR LIBRARY</span><h3>All your games, organized</h3></article>
          <article className="landing-game-card card-front"><img src={images.neon} alt="Futuristic city artwork" /><span>SEARCH IGDB</span><h3>Find your next game</h3><div><i /></div></article>
          <div className="floating-stat"><Icon name="search" /><div><b>IGDB</b><span>GAME DATABASE</span></div></div>
        </div>
      </section>
      <section className="landing-strip"><span>TRACK</span><i /><span>DISCOVER</span><i /><span>REMEMBER</span><i /><span>SHARE</span></section>
    </main> :
    <main className="about-main">
      <section className="about-intro"><p className="eyebrow">ABOUT INVENTORY</p><h1>Games are more than<br /><em>items on a shelf.</em></h1><p>They're places we've been, choices we've made, and stories we carry with us.</p></section>
      <section className="about-story">
        <div className="story-image"><img src={images.city} alt="Friends exploring a city at night" /><span>EST. BY PLAYERS · 2025</span></div>
        <div className="story-copy"><p className="eyebrow">OUR BEGINNING</p><h2>We kept forgetting<br />the games we loved.</h2><p>Inventory started with a familiar problem: sprawling wishlists, forgotten recommendations, and half-finished adventures scattered across different platforms.</p><p>We wanted one thoughtful place that treated a gaming life like a story—not a shopping cart. So we built the tool we wished we had.</p><button className="primary" onClick={() => onNavigate("signin")}>Start your Inventory <span>→</span></button></div>
      </section>
      <section className="about-values"><div><span>01</span><h3>Remember everything</h3><p>Keep the moments, notes, and milestones that made each game yours.</p></div><div><span>02</span><h3>Choose with intention</h3><p>Find what to play next without feeds designed to keep you scrolling.</p></div><div><span>03</span><h3>Share the good stuff</h3><p>Trade thoughtful recommendations with the people you trust.</p></div></section>
    </main>}
    <footer className="public-footer"><div className="brand"><span>ℑ</span>Inventory</div><p>A considered home for your gaming life.</p><span>© 2025 INVENTORY</span></footer>
  </div>;
}

// Sign-in page, leads to create account and password reset.
// "recover" = type your email to get a reset link; "reset" = choose a new password (opened from that link)
type Mode = "signin" | "signup" | "recover" | "reset";

function Auth({ onEnter, onBack }: { onEnter: (user: User) => void; onBack: () => void }) {
  // Open in "reset" mode if the user arrived from the link in a reset email
  const [mode, setMode] = useState<Mode>(() => {
    const params = new URLSearchParams(window.location.search);
    return window.location.pathname === "/reset-password" && params.has("uid") && params.has("token")
      ? "reset"
      : "signin";
  });
  // What the user has typed into each box
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [username, setUsername] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  // Messages shown under the form, and whether we're waiting on Django
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [busy, setBusy] = useState(false);

    const switchMode = (next: Mode) => { setMode(next); setError(""); setInfo(""); };

  // Runs when the main button is clicked (or Enter is pressed in a box)
  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(""); setInfo("");
    
    // Check the reset form before contacting Django
    const params = new URLSearchParams(window.location.search);
    const uid = params.get("uid");
    const token = params.get("token");
    if (mode === "reset") {
      if (!newPassword || !confirmPassword) { setError("Please fill in both password fields."); return; }
      if (newPassword !== confirmPassword) { setError("Passwords do not match."); return; }
      if (!uid || !token) { setError("Invalid password reset link."); return; }
    }

    setBusy(true);
    try {
      if (mode === "recover") {
        setInfo(await requestPasswordReset(email));
      } else if (mode === "reset") {
        setInfo(await confirmPasswordReset(uid!, token!, newPassword));
        window.history.replaceState({}, "", "/"); // remove the used link from the address bar
        setNewPassword(""); setConfirmPassword("");
        setMode("signin"); // not switchMode, so the success message stays visible
      } else {
        const user = mode === "signup" ? await signUp(email, password, username) : await signIn(email, password);
        onEnter(user);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth-shell">
      <div className="auth-art">
        <img src={images.neon} alt="Futuristic city at night" />
        <div className="auth-overlay">
          <div className="brand brand-light"><span>ℑ</span>Inventory</div>
          <div><p className="eyebrow">YOUR NEXT ADVENTURE AWAITS</p><h1>Every game.<br />One journey.</h1><p>Track your backlog, celebrate every completion, and discover what to play next.</p></div>
        </div>
      </div>
      <div className="auth-form">
        <form className="auth-card" onSubmit={submit}>
          <button type="button" className="auth-back" onClick={onBack}>← Back to home</button>
          <div className="mobile-brand brand"><span>ℑ</span>Inventory</div>
                    <p className="eyebrow purple">{mode === "recover" ? "ACCOUNT RECOVERY" : mode === "reset" ? "PASSWORD RESET" : "WELCOME, PLAYER"}</p>
          <h2>{mode === "signup" ? "Create your account" : mode === "recover" ? "Forgot your password?" : mode === "reset" ? "Reset your password" : "Sign in to Inventory"}</h2>
          <p className="muted">{mode === "signup" ? "Start building the backlog you'll actually finish." : mode === "recover" ? "We'll send a secure reset link to your inbox." : mode === "reset" ? "Enter your new password and confirm it below." : "Your library is right where you left it."}</p>
          {mode !== "reset" && <label>Email address<input type="email" required autoComplete="email" placeholder="you@example.com" value={email} onChange={e => setEmail(e.target.value)} /></label>}
          {mode === "reset" && <>
            <label>New password<input type="password" required autoComplete="new-password" placeholder="Enter new password" value={newPassword} onChange={e => setNewPassword(e.target.value)} /></label>
            <label>Confirm password<input type="password" required autoComplete="new-password" placeholder="Confirm new password" value={confirmPassword} onChange={e => setConfirmPassword(e.target.value)} /></label>
          </>}
          {(mode === "signin" || mode === "signup") && <label>Password<input type="password" required autoComplete={mode === "signup" ? "new-password" : "current-password"} placeholder="••••••••" value={password} onChange={e => setPassword(e.target.value)} /></label>}
          {mode === "signup" && <label>Username<input required autoComplete="username" placeholder="Choose a player name" value={username} onChange={e => setUsername(e.target.value)} /></label>}
          {mode === "signin" && <button type="button" className="text-button forgot" onClick={() => switchMode("recover")}>Forgot password?</button>}
          {error && <p className="auth-message auth-error" role="alert">{error}</p>}
          {info && <p className="auth-message" role="status">{info}</p>}
          <button type="submit" className="primary wide" disabled={busy}>{busy ? "Please wait…" : mode === "signup" ? "Create account" : mode === "recover" ? "Send reset link" : mode === "reset" ? "Reset password" : "Sign in"}</button>
          {mode === "recover" || mode === "reset" ? <button type="button" className="text-button center" onClick={() => { if (mode === "reset") window.history.replaceState({}, "", "/"); switchMode("signin"); }}>Back to sign in</button> :
            <p className="switch">{mode === "signup" ? "Already have an account?" : "New to Inventory?"} <button type="button" onClick={() => switchMode(mode === "signup" ? "signin" : "signup")}>{mode === "signup" ? "Sign in" : "Create account"}</button></p>}
        </form>
      </div>
    </div>
  );
}

const featureMeta: Record<string, { eyebrow: string; title: string; copy: string }> = {
  Settings: { eyebrow: "ACCOUNT", title: "Settings", copy: "Manage your profile, preferences, privacy, and account." },
  Recommendations: { eyebrow: "DISCOVER", title: "Games picked for you", copy: "Personal recommendations based on your ratings, play history, and favorite genres." },
  "Add games": { eyebrow: "YOUR LIBRARY", title: "Add games", copy: "Search the catalog and grow your backlog." },
  "Remove games": { eyebrow: "LIBRARY MANAGEMENT", title: "Remove games", copy: "Choose games you no longer want to track." },
  "Move games": { eyebrow: "ORGANIZE", title: "Move games between lists", copy: "Keep every game in the right place as your plans change." },
  Reviews: { eyebrow: "YOUR VOICE", title: "Reviews", copy: "Rate finished adventures and share what made them memorable." },
  "Sign up": { eyebrow: "NEW PLAYER", title: "Sign up", copy: "Create an account and start tracking your gaming life." },
  "Sign in": { eyebrow: "WELCOME BACK", title: "Sign in", copy: "Continue exactly where you left off." },
  Recovery: { eyebrow: "ACCOUNT RECOVERY", title: "Recover your account", copy: "We'll send a secure recovery link to your verified email." },
  Search: { eyebrow: "GAME DATABASE", title: "Search games", copy: "Search by title, studio, genre, platform, or release year." },
  Journal: { eyebrow: "ACTIVITY TRACKER", title: "Your gaming journal", copy: "Write down what happened in the games you're playing right now." },

  Media: { eyebrow: "SCREENSHOTS · CLIPS", title: "Your game media", copy: "Upload screenshots and video clips from the games you're playing." },
};

export function FeaturePage({ view, games, onAdd, onRemove, onMove, notify, onDeleteAccount, onDragStart, onDragEnd, onDropToStatus }: {
  view: string;
  games: Game[];
  availableGames?: Game[];
  onAdd: (game: Game, status?: GameStatus) => void;
  onRemove: (id: number) => void;
  onMove: (id: number, status: GameStatus) => void;
  notify: (message: string) => void;
  onDeleteAccount?: (password: string) => Promise<void>;
  onDragStart?: (id: number) => void;
  onDragEnd?: () => void;
  onDropToStatus?: (status: GameStatus) => void;
}) {
  const meta = featureMeta[view];
  const accountView = ["Sign up", "Sign in", "Recovery"].includes(view);
  // Account deletion: what's typed in the confirm box and password box
  const [deleteText, setDeleteText] = useState("");
  const [deletePassword, setDeletePassword] = useState("");
  const [deleting, setDeleting] = useState(false);
  const confirmDelete = async () => {
    setDeleting(true);
    try {
      if (!onDeleteAccount) throw new Error("Account deletion is unavailable.");
      await onDeleteAccount(deletePassword);
    } catch (err) {
      notify(err instanceof Error ? err.message : "Couldn't delete your account. Please try again.");
      setDeleting(false);
    }
  };
  return <div className="feature-page">
    <div className="feature-head"><div><p className="eyebrow purple">{meta.eyebrow}</p><h1>{meta.title}</h1><p>{meta.copy}</p></div><span>INVENTORY</span></div>

    {accountView && <section className="standalone-card auth-view">
      <div className="auth-view-copy"><span className="feature-glyph"><Icon name={view === "Recovery" ? "link" : "users"} size={25} /></span><h2>{view === "Recovery" ? "Find your account" : view === "Sign in" ? "Good to see you again" : "Begin your quest"}</h2><p>{view === "Recovery" ? "Enter the email connected to your account." : "Use your email and password to continue."}</p></div>
      <div className="view-form"><label>Email address<input placeholder="alex@example.com" /></label>{view !== "Recovery" && <label>Password<input type="password" placeholder="••••••••" /></label>}{view === "Sign up" && <label>Player name<input placeholder="Your public name" /></label>}<button className="primary" onClick={() => notify(view === "Recovery" ? "Recovery email sent" : "Account details saved")}>{view === "Recovery" ? "Send recovery link" : view === "Sign in" ? "Sign in securely" : "Create my account"}</button></div>
    </section>}

    {view === "Settings" && <div className="settings-layout">
      <section className="standalone-card settings-card"><div className="settings-title"><span className="feature-glyph"><Icon name="users" size={22} /></span><div><h2>Profile</h2><p>Update how you appear across Inventory.</p></div></div><div className="settings-form"><label>Display name<input defaultValue="Alex Morgan" /></label><label>Email address<input defaultValue="alex@inventory.gg" /></label><label>Profile visibility<select defaultValue="Friends only"><option>Public</option><option>Friends only</option><option>Private</option></select></label><button className="primary" onClick={() => notify("Settings saved")}>Save changes</button></div></section>
            <section className="standalone-card danger-zone"><span className="feature-glyph danger-glyph"><Icon name="trash" size={25} /></span><div><p className="eyebrow danger">DANGER ZONE</p><h2>Delete your account</h2><p>This permanently removes your profile, library, reviews, journal entries, and friend connections. Export your data first if you'd like to keep a copy.</p><label>Type DELETE to confirm<input placeholder="DELETE" value={deleteText} onChange={e => setDeleteText(e.target.value)} /></label><label>Your password<input type="password" autoComplete="current-password" placeholder="••••••••" value={deletePassword} onChange={e => setDeletePassword(e.target.value)} /></label><div><button className="secondary" onClick={() => notify("Your archive is being prepared")}>Export my data</button><button className="delete-button" disabled={deleteText !== "DELETE" || !deletePassword || deleting} onClick={confirmDelete}>{deleting ? "Deleting…" : "Delete account"}</button></div></div></section>
    </div>}

    {view === "Search" && <><GameSearch label="Search IGDB games" placeholder="Search games by title..." onAdd={onAdd} existingGames={games} /><div className="filter-row"><button className="active">All games</button><button>PC</button><button>PlayStation</button><button>Xbox</button><button>Nintendo</button></div></>}

    {view === "Add games" && <GameSearch label="Search games to add" placeholder="Search games by title..." onAdd={onAdd} existingGames={games} />}

    {view === "Remove games" && <><div className="selection-bar"><span><b>{games.length}</b> games in your library</span><span>Select a game to remove it from your account</span></div><FeatureGames games={games} action="Remove" notify={notify} onRemove={onRemove} /></>}

    {view === "Move games" && <section className="board">{gameStatuses.map(status => <div className="board-column" key={status} onDragOver={e => e.preventDefault()} onDrop={() => onDropToStatus?.(status)}><div><h3>{status}</h3><span>{games.filter(g => g.status === status).length}</span></div>{games.filter(g => g.status === status).map(game => <article key={game.id} draggable onDragStart={() => onDragStart?.(game.id)} onDragEnd={() => onDragEnd?.()}><img src={game.image} alt="" /><div><b>{game.title}</b><small>{game.platform} · {game.hours}h</small><select value={game.status} onChange={e => { const status = gameStatuses.find(candidate => candidate === e.target.value); if (status) onMove(game.id, status); }}>{gameStatuses.map(status => <option key={status}>{status}</option>)}</select><button className="remove-action" onClick={() => onRemove(game.id)}><Icon name="trash" /> Remove</button></div></article>)}</div>)}</section>}

    {view === "Reviews" && <ReviewsView games={games} notify={notify} />}

    {view === "Journal" && <JournalView games={games} notify={notify} />}

    {view === "Sharing" && <section className="sharing-grid"><div className="share-preview"><div className="share-banner"><img src={images.neon} alt="" /><div><span>INVENTORY COLLECTION</span><h2>Alex's must-play adventures</h2><p>12 games · Updated today</p></div></div><div className="share-covers">{games.map(g=><img key={g.id} src={g.image} alt="" />)}</div></div><div className="standalone-card share-settings"><h2>Share your list</h2><p>Anyone with the link can view this collection.</p><label>Share link<div className="copy-field"><input value="inventory.gg/alex/adventures" readOnly /><button onClick={() => notify("Share link copied")}><Icon name="link" /></button></div></label><div className="share-buttons"><button onClick={() => notify("Shared with friends")}><Icon name="users" />Friends</button><button onClick={() => notify("Share sheet opened")}><Icon name="share" />More</button></div></div></section>}

    {view === "Media" && <MediaView games={games} notify={notify} />}
  </div>;
}
// ---- Reviews ----------------------------------------------------------------
// Left: pick a game, mark it Positive or Negative, flag spoilers, write the review.
// Right: your saved reviews. Publishing again for the same game updates that review.
function ReviewsView({ games, notify }: { games: Game[]; notify: (message: string) => void }) {
  const [reviews, setReviews] = useState<Review[]>([]);
  const [loading, setLoading] = useState(true);
  const [gameId, setGameId] = useState("");
  const [positive, setPositive] = useState<boolean | null>(null);
  const [spoilers, setSpoilers] = useState(false);
  const [body, setBody] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const selected = games.find(game => String(game.id) === gameId) ?? games[0];
  const existing = selected ? reviews.find(review => review.igdbId === selected.id) : undefined;

  useEffect(() => {
    listReviews()
      .then(setReviews)
      .catch(err => setError(err instanceof Error ? err.message : "Couldn't load your reviews."))
      .finally(() => setLoading(false));
  }, []);

  // Load a saved review back into the form so it can be edited
  const edit = (review: Review) => {
    setGameId(String(review.igdbId));
    setPositive(review.positive);
    setSpoilers(review.containsSpoilers);
    setBody(review.body);
    setError("");
  };

  const publish = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected || positive === null || !body.trim()) return;
    setSaving(true); setError("");
    try {
      const saved = await saveReview(selected, positive, spoilers, body.trim());
      setReviews(prev => [saved, ...prev.filter(review => review.id !== saved.id)]);
      setPositive(null); setSpoilers(false); setBody("");
      notify(existing ? "Review updated" : "Review published");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Couldn't save your review.");
    } finally {
      setSaving(false);
    }
  };

  const remove = async (id: string) => {
    try {
      await deleteReview(id);
      setReviews(prev => prev.filter(review => review.id !== id));
      notify("Review deleted");
    } catch (err) {
      notify(err instanceof Error ? err.message : "Couldn't delete that review.");
    }
  };

  return <section className="reviews-layout">
    <form className="review-editor standalone-card content-composer" onSubmit={publish}>
      <p className="collection-label">{existing ? "EDIT YOUR REVIEW" : "WRITE A REVIEW"}</p>
      {games.length === 0 ? <p className="igdb-message">Add a game to your library before writing a review.</p> : <>
        <label>Game<select value={selected ? String(selected.id) : ""} onChange={e => setGameId(e.target.value)}>{games.map(game => <option key={game.id} value={game.id}>{game.title}</option>)}</select></label>
        <div className="review-options">
          <div className="review-verdict" role="group" aria-label="Recommendation">
                        <label className="review-check"><input type="checkbox" checked={positive === true} onChange={e => setPositive(e.target.checked ? true : null)} /> Positive</label>
            <label className="review-check"><input type="checkbox" checked={positive === false} onChange={e => setPositive(e.target.checked ? false : null)} /> Negative</label>
          </div>
          <label className="spoiler-toggle"><input type="checkbox" checked={spoilers} onChange={e => setSpoilers(e.target.checked)} /> Contains spoilers</label>
        </div>
        <label>Review<textarea value={body} maxLength={5000} placeholder="What did you think?" onChange={e => setBody(e.target.value)} /></label>
        <div className="composer-actions"><span>{body.length} / 5000</span><button type="submit" className="primary" disabled={saving || positive === null || !body.trim()}>{saving ? "Saving…" : existing ? "Update review" : "Publish review"}</button></div>
      </>}
      {error && <p className="igdb-message igdb-error" role="alert">{error}</p>}
    </form>

    <div className="review-list">
      <p className="collection-label">YOUR REVIEWS</p>
      {loading ? <p className="igdb-message">Loading your reviews…</p> : reviews.length === 0 ? <p className="igdb-message">You haven't written any reviews yet.</p> :
        reviews.map(review => <article key={review.id}>
          {review.gameImage ? <img src={review.gameImage} alt="" /> : <div className="cover-unavailable">No cover</div>}
          <div className="review-saved">
            <b>{review.gameTitle}</b>
            <div className="review-badges">
              <span className={review.positive ? "review-badge positive" : "review-badge negative"}>{review.positive ? "Positive" : "Negative"}</span>
              <span className="review-badge spoiler">Contains spoilers: {review.containsSpoilers ? "Yes" : "No"}</span>
            </div>
            <p className="journal-body">{review.body}</p>
            <div className="review-actions">
              <button type="button" className="text-button content-delete" onClick={() => edit(review)}>Edit</button>
              <button type="button" className="text-button content-delete" onClick={() => remove(review.id)}><Icon name="trash" size={13} /> Delete</button>
            </div>
          </div>
        </article>)}
    </div>
  </section>;
}
// ---- Journal ----------------------------------------------------------------
// Top: pick one of your "Playing" games and write an entry. Below: your entries.
function JournalView({ games, notify }: { games: Game[]; notify: (message: string) => void }) {
  const playing = games.filter(game => game.status === "Playing");
  const [entries, setEntries] = useState<JournalEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [gameId, setGameId] = useState("");
  const [body, setBody] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const selected = playing.find(game => String(game.id) === gameId) ?? playing[0];

  useEffect(() => {
    listJournal()
      .then(setEntries)
      .catch(err => setError(err instanceof Error ? err.message : "Couldn't load your journal."))
      .finally(() => setLoading(false));
  }, []);

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected || !body.trim()) return;
    setSaving(true); setError("");
    try {
      const entry = await createJournal(selected, body.trim());
      setEntries(prev => [entry, ...prev]);
      setBody("");
      notify("Journal entry saved");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Couldn't save your entry.");
    } finally {
      setSaving(false);
    }
  };

  const remove = async (id: string) => {
    try {
      await deleteJournal(id);
      setEntries(prev => prev.filter(entry => entry.id !== id));
      notify("Journal entry deleted");
    } catch (err) {
      notify(err instanceof Error ? err.message : "Couldn't delete that entry.");
    }
  };

  return <section className="journal-view">
    <form className="standalone-card content-composer" onSubmit={save}>
      <p className="collection-label">NEW JOURNAL ENTRY</p>
      {playing.length === 0 ? <p className="igdb-message">Move a game to <b>Playing</b> to start writing journal entries about it.</p> : <>
        <label>Game<select value={selected ? String(selected.id) : ""} onChange={e => setGameId(e.target.value)}>{playing.map(game => <option key={game.id} value={game.id}>{game.title}</option>)}</select></label>
        <label>Entry<textarea value={body} maxLength={5000} placeholder="What happened in your session?" onChange={e => setBody(e.target.value)} /></label>
        <div className="composer-actions"><span>{body.length} / 5000</span><button type="submit" className="primary" disabled={saving || !body.trim()}>{saving ? "Saving…" : "Save entry"}</button></div>
      </>}
      {error && <p className="igdb-message igdb-error" role="alert">{error}</p>}
    </form>

    <div className="journal-days">
      <p className="collection-label">YOUR ENTRIES</p>
      {loading ? <p className="igdb-message">Loading your journal…</p> : entries.length === 0 ? <p className="igdb-message">No journal entries yet.</p> :
        entries.map(entry => {
          const date = new Date(entry.createdAt);
          return <article key={entry.id}>
            <div className="date"><b>{date.getDate()}</b><span>{date.toLocaleString("en-US", { month: "short" }).toUpperCase()}</span></div>
            <span className="line-dot" />
            {entry.gameImage ? <img src={entry.gameImage} alt="" /> : <div className="cover-unavailable">No cover</div>}
            <div>
              <h3>{entry.gameTitle}</h3>
              <p className="journal-body">{entry.body}</p>
              <small><Icon name="clock" size={13} />{date.toLocaleString("en-US", { dateStyle: "medium", timeStyle: "short" })}</small>
              <button type="button" className="text-button content-delete" onClick={() => remove(entry.id)}><Icon name="trash" size={13} /> Delete</button>
            </div>
          </article>;
        })}
    </div>
  </section>;
}

// ---- Media ------------------------------------------------------------------
// Top: pick one of your "Playing" games and upload a screenshot or clip.
// Below: every game you've uploaded for, each with its screenshots and videos.
const MAX_IMAGE_MB = 10;
const MAX_VIDEO_MB = 100;

function MediaView({ games, notify }: { games: Game[]; notify: (message: string) => void }) {
  const playing = games.filter(game => game.status === "Playing");
  const [items, setItems] = useState<MediaItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [gameId, setGameId] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [caption, setCaption] = useState("");
  const [inputKey, setInputKey] = useState(0); // changing this clears the file picker
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const selected = playing.find(game => String(game.id) === gameId) ?? playing[0];

  useEffect(() => {
    listMedia()
      .then(setItems)
      .catch(err => setError(err instanceof Error ? err.message : "Couldn't load your media."))
      .finally(() => setLoading(false));
  }, []);

  // One group per game, newest upload first
  const groups = useMemo(() => {
    const byGame = new Map<number, MediaItem[]>();
    for (const item of items) byGame.set(item.igdbId, [...(byGame.get(item.igdbId) ?? []), item]);
    return [...byGame.values()];
  }, [items]);

  const upload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected || !file) return;
    const isVideo = file.type.startsWith("video/");
    const limitMb = isVideo ? MAX_VIDEO_MB : MAX_IMAGE_MB;
    if (file.size > limitMb * 1024 * 1024) { setError(`${isVideo ? "Videos" : "Screenshots"} can be at most ${limitMb} MB.`); return; }
    setUploading(true); setError("");
    try {
      const item = await uploadMedia(selected, file, caption.trim());
      setItems(prev => [item, ...prev]);
      setFile(null); setCaption(""); setInputKey(key => key + 1);
      notify(item.kind === "video" ? "Video uploaded" : "Screenshot uploaded");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed. Please try again.");
    } finally {
      setUploading(false);
    }
  };

  const remove = async (id: string) => {
    try {
      await deleteMedia(id);
      setItems(prev => prev.filter(item => item.id !== id));
      notify("Upload deleted");
    } catch (err) {
      notify(err instanceof Error ? err.message : "Couldn't delete that upload.");
    }
  };

  return <section className="media-view">
    <form className="standalone-card content-composer" onSubmit={upload}>
      <p className="collection-label">UPLOAD A SCREENSHOT OR VIDEO</p>
      {playing.length === 0 ? <p className="igdb-message">Move a game to <b>Playing</b> to start uploading screenshots and clips for it.</p> : <>
        <label>Game<select value={selected ? String(selected.id) : ""} onChange={e => setGameId(e.target.value)}>{playing.map(game => <option key={game.id} value={game.id}>{game.title}</option>)}</select></label>
        <label>File<input key={inputKey} type="file" accept="image/jpeg,image/png,image/gif,image/webp,video/mp4,video/quicktime,video/webm" onChange={e => setFile(e.target.files?.[0] ?? null)} /></label>
        <label>Caption (optional)<input value={caption} maxLength={300} placeholder="Say something about it" onChange={e => setCaption(e.target.value)} /></label>
        <div className="composer-actions"><span>Screenshots up to {MAX_IMAGE_MB} MB · videos up to {MAX_VIDEO_MB} MB</span><button type="submit" className="primary" disabled={uploading || !file}>{uploading ? "Uploading…" : "Upload"}</button></div>
      </>}
      {error && <p className="igdb-message igdb-error" role="alert">{error}</p>}
    </form>

    {loading ? <p className="igdb-message">Loading your media…</p> : groups.length === 0 ? <p className="igdb-message">No screenshots or videos yet.</p> :
      groups.map(group => {
        const first = group[0];
        const videos = group.filter(item => item.kind === "video").length;
        const shots = group.length - videos;
        return <div className="media-game" key={first.igdbId}>
          <div className="media-game-head">
            {first.gameImage && <img src={first.gameImage} alt="" />}
            <div><h3>{first.gameTitle}</h3><span>{shots} screenshot{shots === 1 ? "" : "s"} · {videos} video{videos === 1 ? "" : "s"}</span></div>
          </div>
          <div className="media-grid">
            {group.map(item => <figure key={item.id}>
              {item.kind === "video"
                ? <video src={item.url} controls preload="metadata" />
                : <a href={item.url} target="_blank" rel="noreferrer"><img src={item.url} alt={item.caption || `${item.gameTitle} screenshot`} /></a>}
              <figcaption><span>{item.caption}</span><button type="button" className="text-button content-delete" aria-label="Delete upload" onClick={() => remove(item.id)}><Icon name="trash" size={13} /></button></figcaption>
            </figure>)}
          </div>
        </div>;
      })}
  </section>;
}
function FeatureGames({ games, action, notify, onAction, onRemove }: { games: Game[]; action: string; notify: (message: string) => void; onAction?: (game: Game) => void; onRemove?: (id: number) => void }) {
  return <div className="catalog-grid">{games.map(game => <article key={game.id}>{game.image ? <img src={game.image} alt="" /> : <div className="cover-unavailable" role="img" aria-label={`${game.title}: cover art unavailable`}>Cover art unavailable</div>}<div><span>{game.genre} · {game.platform}</span><h3>{game.title}</h3><p><Icon name="star" size={13} /> {game.score ?? "—"} <i /> {game.hours || "—"}h played</p><button className={action === "Remove" ? "remove-action" : "secondary"} onClick={() => { if (action === "Add" && onAction) { onAction(game); return; } onRemove?.(game.id); notify(action === "Remove" ? `${game.title} removed` : `Opening ${game.title}`); }}>{action === "Add" && <Icon name="plus" />}{action === "Remove" && <Icon name="trash" />}{action}</button></div></article>)}</div>;
}

export default function App() {
  // The signed-in account from Django (null = nobody signed in)
  const [user, setUser] = useState<User | null>(null);
  const [checkingSession, setCheckingSession] = useState(true);
  const [publicView, setPublicView] = useState<"main" | "about" | "signin">("main");
  const [games, setGames] = useState<Game[]>([]);
  //const [games, setGames] = useState<Game[]>([{ id: 1942, title: "Test Game", genre: "Test", platform: "PC", progress: 0, hours: 0, status: "Playing", image: "", color: "#6f4be5" }]);
  const [activeList, setActiveList] = useState("All games");
  const [query, setQuery] = useState("");
  const [showAdd, setShowAdd] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [toast, setToast] = useState("");
  const [currentView, setCurrentView] = useState("Recommendations");

const [aiRecommendation, setAIRecommendation] = useState<AIRecommendation | null>(null);
const [aiLoading, setAILoading] = useState(false);
const [aiError, setAIError] = useState("");
const [previousRecommendations, setPreviousRecommendations] = useState<string[]>([]);
// Load the appropriate demo library for the signed-in account
useEffect(() => {
  setAIRecommendation(null);
  setPreviousRecommendations([]);
  setAIError("");
  setActiveList("All games");
  setQuery("");
}, [user]);
// Load the signed-in player's saved library from Django
useEffect(() => {
  if (!user) { setGames([]); return; }
  listLibrary()
    .then(setGames)
    .catch(() => notify("Couldn't load your library. Try refreshing."));
}, [user]);

  const [draggedGameId, setDraggedGameId] = useState<number | null>(null);
  const visibleGames = useMemo(() => games.filter(g => (activeList === "All games" || g.status === activeList) && g.title.toLowerCase().includes(query.toLowerCase())), [games, activeList, query]);
  const featuredGame = games.find(game => game.status === "Playing") ?? games[0];
  const totalHours = games.reduce((total, game) => total + game.hours, 0);
  const notify = (message: string) => { setToast(message); window.setTimeout(() => setToast(""), 2200); };
  const addGame = (game: Game, status: GameStatus = "Backlog") => {
  setShowAdd(false);
  if (games.some(existingGame => existingGame.id === game.id)) return;
  const newGame = { ...game, status };
  setGames(prev => [...prev, newGame]);
  notify(`${game.title} added to ${status.toLowerCase()}`);
  saveLibraryGame(newGame).catch(() => {
    setGames(prev => prev.filter(g => g.id !== game.id));
    notify("Couldn't save that game. Please try again.");
  });
};
  const moveGame = (id: number, status: GameStatus) => {
  const current = games.find(g => g.id === id);
  if (!current) return;
  const updated = { ...current, status, progress: status === "Completed" ? 100 : current.progress };
  setGames(prev => prev.map(g => g.id === id ? updated : g));
  notify(`Game moved to ${status}`);
  saveLibraryGame(updated).catch(() => notify("Couldn't save that change. Refresh and try again."));
};
  const removeGame = (id: number) => {
  setGames(prev => prev.filter(g => g.id !== id));
  notify("Game removed from your library");
  removeLibraryGame(id).catch(() => notify("Couldn't remove that game. Refresh and try again."));
};
  const handleDropToStatus = (status: GameStatus) => {
    if (draggedGameId === null) return;
    moveGame(draggedGameId, status);
    setDraggedGameId(null);
  };

    const handleAIRecommendation = async () => {
    setAILoading(true);
    setAIError("");
    setAIRecommendation(null);
    try {
      const backlogGames = games.map(game => ({ title: game.title, genre: game.genre, status: game.status }));
      if (backlogGames.length === 0) {
        setAIError("Add a game to your backlog first.");
        return;
      }
      const result = await getAIRecommendation(backlogGames, [], previousRecommendations);
      if (result.source === "gemini" && result.game) {
        setPreviousRecommendations(prev => prev.includes(result.game!) ? prev : [...prev, result.game!]);
      }
      setAIRecommendation(result);
    } catch (error) {
      setAIError(error instanceof Error ? error.message : "Unable to generate a recommendation.");
    } finally {
      setAILoading(false);
    }
  };

  // When the page first loads, ask Django whether this browser is already signed in
  useEffect(() => { getCurrentUser().then(u => { setUser(u); setCheckingSession(false); }); }, []);

  const handleSignOut = async () => {
    try { await signOut(); } catch {  } // signed out locally even if Django is unreachable //comment here should be in the curly braces
    setUser(null); setProfileOpen(false); setPublicView("main");
  };
  
  // Permanently delete the signed-in account (Settings > Danger zone)
  const handleDeleteAccount = async (password: string) => {
    await deleteAccount(password);
    setUser(null); setProfileOpen(false); setCurrentView("Recommendations"); setPublicView("main");
  };

  const displayName = user?.username ?? "";
  const initials = displayName.slice(0, 2).toUpperCase();

    // True when the page was opened from the link in a password reset email
  const urlParams = new URLSearchParams(window.location.search);
  const isResetLink = window.location.pathname === "/reset-password" && urlParams.has("uid") && urlParams.has("token");

  if (checkingSession) return null;
  if (!user) {
    // Clearing the address bar on "Back to home" stops a reset link from keeping you on the sign-in page
    if (publicView === "signin" || isResetLink) return <Auth onEnter={u => { setUser(u); setCurrentView("Recommendations"); }} onBack={() => { window.history.replaceState({}, "", "/"); setPublicView("main"); }} />;
    return <PublicSite page={publicView} onNavigate={setPublicView} />;
  }
  return (
    <div className="app-shell">
      <aside>
        <div className="brand"><span>ℑ</span>Inventory</div>
        <nav className="feature-nav">
          <p>LIBRARY</p>
          {[["compass","Recommendations"],["plus","Add games"],["trash","Remove games"],["library","Move games"],["star","Reviews"],["search","Search"],["journal","Journal"],["play","Media"],["settings","Settings"]].map(([icon, label]) =>
            <button key={label} className={currentView === label ? "active" : ""} onClick={() => setCurrentView(label)}><Icon name={icon} />{label}</button>)}
        </nav>
        <div className="side-bottom">
          {profileOpen && <div className="profile-menu side-profile-menu">
            <strong>{displayName}</strong><span>{user.email}</span><hr />
            <button onClick={() => { setCurrentView("Settings"); setProfileOpen(false); }}><Icon name="settings" />Account settings</button>
            <button onClick={handleSignOut}><Icon name="logout" />Sign out</button>
            <button className="danger" onClick={() => { setCurrentView("Settings"); setProfileOpen(false); notify("Open the danger zone to delete your account"); }}><Icon name="trash" />Delete account</button>
          </div>}
          <div className="mini-user" onClick={() => setProfileOpen(!profileOpen)}><div className="avatar">{initials}</div><div><strong>{displayName}</strong><span>Level 12</span></div><button aria-label="Open account menu"><Icon name="more" /></button></div>
        </div>
      </aside>

      <main>
        <header>
          <button className="mobile-logo brand"><span>ℑ</span></button>
          <div className="search"><Icon name="search" /><input value={query} onChange={e => setQuery(e.target.value)} placeholder="Search your games..." /><kbd>⌘ K</kbd></div>
          <button className="primary" onClick={() => setShowAdd(true)}><Icon name="plus" /> Add game</button>
        </header>

        <div className="content">
          {currentView !== "Recommendations" ? <FeaturePage view={currentView} games={games} onAdd={addGame} onRemove={removeGame} onMove={moveGame} notify={notify} onDeleteAccount={handleDeleteAccount} onDragStart={id => setDraggedGameId(id)} onDragEnd={() => setDraggedGameId(null)} onDropToStatus={handleDropToStatus} /> : <>
          <section className="welcome">
            <div><p className="eyebrow purple">{formattedDate}</p><h1>Good evening, {displayName}.</h1><p>Your backlog isn't getting any smaller. Let's change that.</p></div>
            {/* <div className="streak"><span>7</span><div><strong>day streak</strong><small>Keep it going</small></div></div> */}
          </section>

          <section className="hero">
            {featuredGame ? <>
              {featuredGame.image && <img src={featuredGame.image} alt={`${featuredGame.title} cover art`} />}
              <div className="hero-shade" />
              <div className="hero-content">
                <span className="chip">{featuredGame.status.toUpperCase()}</span>
                <h2>{featuredGame.title}</h2>
                <p>{featuredGame.genre} · {featuredGame.platform}</p>
                <div className="hero-progress"><span><b>{featuredGame.progress}%</b> complete</span><div><i style={{ width: `${featuredGame.progress}%` }} /></div><span>{featuredGame.hours}h played</span></div>
                <div className="hero-actions"><button className="glass-button" onClick={() => setCurrentView("Journal")}><Icon name="journal" /> Add journal entry</button></div>
              </div>
              {featuredGame.score !== undefined && <div className="hero-rating"><Icon name="star" /><b>{featuredGame.score}</b><span>IGDB RATING</span></div>}
            </> : <div className="hero-empty">
              <span className="chip">YOUR GAME LIBRARY</span>
              <h2>Start your collection</h2>
              <p>Search IGDB for real games and add one to your backlog.</p>
              <button className="light-button" onClick={() => setCurrentView("Add games")}><Icon name="search" /> Browse games</button>
            </div>}
          </section>

          <section className="stats">
            <div><span className="stat-icon purple-bg"><Icon name="play" /></span><p>Currently playing<strong>{games.filter(g => g.status === "Playing").length}</strong><small>Games in progress</small></p></div>
            <div><span className="stat-icon blue-bg"><Icon name="library" /></span><p>In your backlog<strong>{games.filter(g => g.status === "Backlog").length}</strong><small>Games to play</small></p></div>
            <div><span className="stat-icon green-bg"><Icon name="check" /></span><p>Completed<strong>{games.filter(g => g.status === "Completed").length}</strong><small>Games finished</small></p></div>
            <div><span className="stat-icon orange-bg"><Icon name="clock" /></span><p>Time played<strong>{totalHours}h</strong><small>Across your library</small></p></div>
          </section>

          <div className="section-title"><div><p className="eyebrow">YOUR LIBRARY</p><h2>Keep the momentum</h2></div><button onClick={() => setActiveList("All games")}>View all games →</button></div>
          <div className="tabs">{["All games", "Playing", "Backlog", "Completed"].map(x => <button className={activeList === x ? "active" : ""} onClick={() => setActiveList(x)} key={x}>{x}</button>)}</div>
          <section className="game-grid">
            {visibleGames.map(game => <article className="game-card" key={game.id} draggable onDragStart={() => setDraggedGameId(game.id)} onDragEnd={() => setDraggedGameId(null)}>
              <div className="cover">{game.image ? <img src={game.image} alt="" /> : <div className="cover-unavailable" role="img" aria-label={`${game.title}: cover art unavailable`}>Cover art unavailable</div>}<span>{game.platform}</span><div className="card-menu">
                <button><Icon name="more" /></button>
                <div className="card-pop"><p>Move to</p>{gameStatuses.map(status => <button onClick={() => moveGame(game.id, status)} key={status}>{status}</button>)}<button className="danger" onClick={() => removeGame(game.id)}>Remove game</button></div>
              </div></div>
              <div className="card-info"><div><small>{game.genre}</small><h3>{game.title}</h3></div><span className="rating"><Icon name="star" size={13} />{game.score}</span></div>
              <div className="progress-row"><div><i style={{ width: `${game.progress}%`, background: game.color }} /></div><span>{game.progress}%</span></div>
              <div className="card-meta"><span><Icon name="clock" size={14} />{game.hours}h played</span><button onClick={() => setCurrentView("Reviews")}>Write review</button></div>
            </article>)}
          </section>

          <section className="lower-grid">
            <div className="recommend">
              <div className="section-title"><div><p className="eyebrow">MADE FOR YOU</p><h2>Your next obsession</h2></div><button>See all →</button></div>
              <div className="recommend-card">
  <img
    src={
      games.find(g => g.title === aiRecommendation?.game)?.image
      ?? images.tower
    }
    alt="Recommended game artwork"
  />

  <div>
    <span className="match">
      {aiRecommendation
        ? aiRecommendation.source === "gemini"
          ? "GEMINI AI RECOMMENDATION"
          : "FALLBACK RECOMMENDATION"
        : "AI GAME RECOMMENDATIONS"}
    </span>

    <h3>
      {aiRecommendation?.game ?? "Discover your next game"}
    </h3>

    <p>
      {aiRecommendation?.reason
        ?? "Let Gemini help you choose what to play next from your backlog."}
    </p>

    <div>
      <button
        className="primary small"
        onClick={handleAIRecommendation}
        disabled={aiLoading}
      >
        {aiLoading ? "Thinking..." : "Recommend with Gemini AI"}
      </button>
    </div>

    {aiError && (
      <p role="alert">{aiError}</p>
    )}
  </div>
</div>
            </div>
            <div className="activity">
              <div className="section-title"><div><p className="eyebrow">JOURNAL</p><h2>Recent activity</h2></div><button onClick={() => setCurrentView("Journal")}>Open journal →</button></div>
              <div className="timeline"><p className="empty-library-message">Your game activity will appear here as you use your library.</p></div>
            </div>
          </section>
          </>}
        </div>
      </main>

      {showAdd && <div className="modal-backdrop" onMouseDown={() => setShowAdd(false)}>
        <div className="modal" onMouseDown={e => e.stopPropagation()}><button className="modal-close" onClick={() => setShowAdd(false)}><Icon name="x" /></button><p className="eyebrow purple">SEARCH THE CATALOG</p><h2>Add a game</h2>
          <GameSearch label="Search games to add" placeholder="Search IGDB for a game..." onAdd={addGame} existingGames={games} />
        </div>
      </div>}
      {toast && <div className="toast"><Icon name="check" />{toast}</div>}
    </div>
  );
}
