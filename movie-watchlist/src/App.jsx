import { useState, useMemo, useEffect } from "react";

const GENRES = ["Action", "Comedy", "Drama", "Horror", "Sci-Fi", "Romance", "Thriller", "Animation", "Documentary", "Fantasy"];

const SAMPLE_MOVIES = [
  { id: "1", title: "Inception", director: "Christopher Nolan", genre: "Sci-Fi", releaseYear: 2010, status: "Watched", rating: 5, createdAt: new Date("2024-01-15").toISOString() },
  { id: "2", title: "The Grand Budapest Hotel", director: "Wes Anderson", genre: "Comedy", releaseYear: 2014, status: "Watched", rating: 4, createdAt: new Date("2024-02-10").toISOString() },
  { id: "3", title: "Parasite", director: "Bong Joon-ho", genre: "Thriller", releaseYear: 2019, status: "Watched", rating: 5, createdAt: new Date("2024-03-01").toISOString() },
  { id: "4", title: "Dune: Part Two", director: "Denis Villeneuve", genre: "Sci-Fi", releaseYear: 2024, status: "Watchlist", rating: null, createdAt: new Date("2024-03-20").toISOString() },
  { id: "5", title: "The Shawshank Redemption", director: "Frank Darabont", genre: "Drama", releaseYear: 1994, status: "Watched", rating: 5, createdAt: new Date("2024-01-05").toISOString() },
  { id: "6", title: "Spirited Away", director: "Hayao Miyazaki", genre: "Animation", releaseYear: 2001, status: "Watchlist", rating: null, createdAt: new Date("2024-04-01").toISOString() },
];

const genreColors = {
  "Action": "#e63946", "Comedy": "#f4a261", "Drama": "#2a9d8f",
  "Horror": "#6d2b3d", "Sci-Fi": "#457b9d", "Romance": "#e76f51",
  "Thriller": "#264653", "Animation": "#e9c46a", "Documentary": "#606c38", "Fantasy": "#7b2d8b"
};

function StarRating({ value, onChange, readonly = false }) {
  const [hovered, setHovered] = useState(null);
  return (
    <div style={{ display: "flex", gap: "2px", cursor: readonly ? "default" : "pointer" }}>
      {[1, 2, 3, 4, 5].map(star => (
        <span
          key={star}
          onMouseEnter={() => !readonly && setHovered(star)}
          onMouseLeave={() => !readonly && setHovered(null)}
          onClick={() => !readonly && onChange && onChange(star === value ? null : star)}
          style={{
            fontSize: readonly ? "14px" : "20px",
            color: (hovered ?? value) >= star ? "#f4c430" : "#3a3a4a",
            transition: "color 0.15s, transform 0.1s",
            transform: !readonly && (hovered ?? value) >= star ? "scale(1.2)" : "scale(1)",
            display: "inline-block",
            userSelect: "none",
          }}
        >★</span>
      ))}
    </div>
  );
}

function MovieCard({ movie, onEdit, onDelete, onToggleStatus }) {
  const [confirmDelete, setConfirmDelete] = useState(false);
  const color = genreColors[movie.genre] || "#666";
  return (
    <div style={{
      background: "linear-gradient(135deg, #1a1a2e 0%, #16213e 100%)",
      border: "1px solid rgba(255,255,255,0.07)",
      borderLeft: "3px solid " + color,
      borderRadius: "12px",
      padding: "20px",
      display: "flex",
      flexDirection: "column",
      gap: "10px",
      position: "relative",
      overflow: "hidden",
      transition: "transform 0.2s, box-shadow 0.2s",
    }}
      onMouseEnter={e => { e.currentTarget.style.transform = "translateY(-3px)"; e.currentTarget.style.boxShadow = "0 12px 40px rgba(0,0,0,0.4)"; }}
      onMouseLeave={e => { e.currentTarget.style.transform = "translateY(0)"; e.currentTarget.style.boxShadow = "none"; }}
    >
      <div style={{ position: "absolute", top: -30, right: -30, width: 100, height: 100, borderRadius: "50%", background: color, opacity: 0.06, pointerEvents: "none" }} />
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: "8px" }}>
        <div style={{ flex: 1 }}>
          <h3 style={{ margin: 0, fontSize: "17px", fontFamily: "'Playfair Display', Georgia, serif", color: "#f0ece3", lineHeight: 1.3 }}>{movie.title}</h3>
          <p style={{ margin: "3px 0 0", fontSize: "12px", color: "#8a8a9a", fontFamily: "monospace" }}>{movie.director} · {movie.releaseYear}</p>
        </div>
        <button onClick={() => onToggleStatus(movie.id)} style={{
          padding: "4px 10px", borderRadius: "20px", border: "none", cursor: "pointer", fontSize: "11px", fontWeight: 700, letterSpacing: "0.05em",
          background: movie.status === "Watched" ? "rgba(42,157,143,0.2)" : "rgba(244,162,97,0.2)",
          color: movie.status === "Watched" ? "#2a9d8f" : "#f4a261",
          transition: "background 0.2s", whiteSpace: "nowrap",
        }}>
          {movie.status === "Watched" ? "✓ WATCHED" : "⊕ WATCHLIST"}
        </button>
      </div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <span style={{ display: "inline-block", padding: "2px 9px", borderRadius: "4px", fontSize: "11px", fontWeight: 600, background: color + "22", color: color, letterSpacing: "0.05em" }}>{movie.genre}</span>
        {movie.rating ? <StarRating value={movie.rating} readonly /> : <span style={{ fontSize: "11px", color: "#555" }}>Not rated</span>}
      </div>
      <div style={{ display: "flex", gap: "8px", borderTop: "1px solid rgba(255,255,255,0.05)", paddingTop: "10px" }}>
        <button onClick={() => onEdit(movie)} style={{ padding: "5px 12px", borderRadius: "6px", border: "1px solid #6060a033", cursor: "pointer", fontSize: "12px", background: "transparent", color: "#6060a0" }}>✎ Edit</button>
        {!confirmDelete
          ? <button onClick={() => setConfirmDelete(true)} style={{ padding: "5px 12px", borderRadius: "6px", border: "1px solid #e6394633", cursor: "pointer", fontSize: "12px", background: "transparent", color: "#e63946" }}>✕ Delete</button>
          : <>
            <button onClick={() => onDelete(movie.id)} style={{ padding: "5px 12px", borderRadius: "6px", border: "none", cursor: "pointer", fontSize: "12px", fontWeight: 600, background: "#e63946", color: "#fff" }}>Confirm</button>
            <button onClick={() => setConfirmDelete(false)} style={{ padding: "5px 12px", borderRadius: "6px", border: "1px solid #6060a033", cursor: "pointer", fontSize: "12px", background: "transparent", color: "#6060a0" }}>Cancel</button>
          </>
        }
      </div>
    </div>
  );
}

function MovieModal({ movie, onSave, onClose }) {
  const isEdit = !!movie?.id;
  const [form, setForm] = useState({
    title: movie?.title || "",
    director: movie?.director || "",
    genre: movie?.genre || GENRES[0],
    releaseYear: movie?.releaseYear || new Date().getFullYear(),
    status: movie?.status || "Watchlist",
    rating: movie?.rating || null,
  });
  const [errors, setErrors] = useState({});

  const validate = () => {
    const e = {};
    if (!form.title.trim()) e.title = "Title is required";
    if (!form.director.trim()) e.director = "Director is required";
    if (!form.releaseYear || form.releaseYear < 1888 || form.releaseYear > 2030) e.releaseYear = "Enter a valid year (1888-2030)";
    return e;
  };

  const handleSubmit = () => {
    const e = validate();
    if (Object.keys(e).length) { setErrors(e); return; }
    onSave({ ...form, releaseYear: Number(form.releaseYear) });
  };

  const inputStyle = { background: "#0d0d1a", borderRadius: "8px", padding: "10px 14px", color: "#f0ece3", fontSize: "14px", outline: "none", fontFamily: "'Playfair Display', serif" };
  const labelStyle = { fontSize: "11px", color: "#8a8a9a", letterSpacing: "0.1em", textTransform: "uppercase", fontFamily: "monospace" };

  return (
    <div style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.75)", display: "flex", alignItems: "center", justifyContent: "center", zIndex: 1000, padding: "20px" }}
      onClick={e => e.target === e.currentTarget && onClose()}>
      <div style={{ background: "linear-gradient(160deg, #1a1a2e, #12122a)", border: "1px solid rgba(255,255,255,0.1)", borderRadius: "16px", padding: "32px", width: "100%", maxWidth: "480px", display: "flex", flexDirection: "column", gap: "18px" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <h2 style={{ margin: 0, fontFamily: "'Playfair Display', serif", color: "#f0ece3", fontSize: "22px" }}>{isEdit ? "Edit Movie" : "Add Movie"}</h2>
          <button onClick={onClose} style={{ background: "none", border: "none", color: "#8a8a9a", fontSize: "22px", cursor: "pointer" }}>×</button>
        </div>
        {[["Title", "title"], ["Director", "director"]].map(([label, key]) => (
          <div key={key} style={{ display: "flex", flexDirection: "column", gap: "5px" }}>
            <label style={labelStyle}>{label}</label>
            <input value={form[key]} onChange={e => { setForm(f => ({ ...f, [key]: e.target.value })); setErrors(er => ({ ...er, [key]: undefined })); }}
              style={{ ...inputStyle, border: "1px solid " + (errors[key] ? "#e63946" : "rgba(255,255,255,0.1)") }} />
            {errors[key] && <span style={{ fontSize: "11px", color: "#e63946" }}>{errors[key]}</span>}
          </div>
        ))}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "14px" }}>
          <div style={{ display: "flex", flexDirection: "column", gap: "5px" }}>
            <label style={labelStyle}>Genre</label>
            <select value={form.genre} onChange={e => setForm(f => ({ ...f, genre: e.target.value }))}
              style={{ ...inputStyle, border: "1px solid rgba(255,255,255,0.1)", cursor: "pointer" }}>
              {GENRES.map(g => <option key={g} value={g}>{g}</option>)}
            </select>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: "5px" }}>
            <label style={labelStyle}>Year</label>
            <input type="number" value={form.releaseYear} min={1888} max={2030}
              onChange={e => { setForm(f => ({ ...f, releaseYear: e.target.value })); setErrors(er => ({ ...er, releaseYear: undefined })); }}
              style={{ ...inputStyle, border: "1px solid " + (errors.releaseYear ? "#e63946" : "rgba(255,255,255,0.1)") }} />
            {errors.releaseYear && <span style={{ fontSize: "11px", color: "#e63946" }}>{errors.releaseYear}</span>}
          </div>
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: "5px" }}>
          <label style={labelStyle}>Status</label>
          <div style={{ display: "flex", gap: "10px" }}>
            {["Watchlist", "Watched"].map(s => (
              <button key={s} onClick={() => setForm(f => ({ ...f, status: s }))} style={{
                flex: 1, padding: "10px", borderRadius: "8px", cursor: "pointer", fontWeight: 600, fontSize: "13px", transition: "all 0.15s",
                border: "1px solid " + (form.status === s ? (s === "Watched" ? "#2a9d8f" : "#f4a261") : "rgba(255,255,255,0.1)"),
                background: form.status === s ? (s === "Watched" ? "rgba(42,157,143,0.2)" : "rgba(244,162,97,0.2)") : "transparent",
                color: form.status === s ? (s === "Watched" ? "#2a9d8f" : "#f4a261") : "#8a8a9a",
              }}>{s === "Watched" ? "✓ Watched" : "⊕ Watchlist"}</button>
            ))}
          </div>
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
          <label style={labelStyle}>Rating (optional)</label>
          <StarRating value={form.rating} onChange={r => setForm(f => ({ ...f, rating: r }))} />
        </div>
        <div style={{ display: "flex", gap: "10px", paddingTop: "6px" }}>
          <button onClick={onClose} style={{ flex: 1, padding: "12px", borderRadius: "8px", border: "1px solid rgba(255,255,255,0.1)", background: "transparent", color: "#8a8a9a", cursor: "pointer", fontSize: "14px" }}>Cancel</button>
          <button onClick={handleSubmit} style={{ flex: 2, padding: "12px", borderRadius: "8px", border: "none", background: "linear-gradient(135deg, #e63946, #c1121f)", color: "#fff", cursor: "pointer", fontSize: "14px", fontWeight: 700 }}>
            {isEdit ? "Save Changes" : "Add Movie"}
          </button>
        </div>
      </div>
    </div>
  );
}

function StatsBar({ movies }) {
  const watched = movies.filter(m => m.status === "Watched").length;
  const watchlist = movies.filter(m => m.status === "Watchlist").length;
  const rated = movies.filter(m => m.rating);
  const avgRating = rated.length ? (rated.reduce((s, m) => s + m.rating, 0) / rated.length).toFixed(1) : "—";
  return (
    <div style={{ display: "flex", gap: "16px", flexWrap: "wrap" }}>
      {[["Total", movies.length, "#a0a0c0"], ["Watched", watched, "#2a9d8f"], ["Watchlist", watchlist, "#f4a261"], ["Avg Rating", avgRating === "—" ? "—" : avgRating + "★", "#f4c430"]].map(([label, value, color]) => (
        <div key={label} style={{ background: "rgba(255,255,255,0.04)", borderRadius: "10px", padding: "12px 20px", flex: "1 1 80px", minWidth: "80px", textAlign: "center", border: "1px solid rgba(255,255,255,0.06)" }}>
          <div style={{ fontSize: "22px", fontWeight: 700, color, fontFamily: "monospace" }}>{value}</div>
          <div style={{ fontSize: "11px", color: "#6a6a7a", textTransform: "uppercase", letterSpacing: "0.08em", marginTop: "2px" }}>{label}</div>
        </div>
      ))}
    </div>
  );
}

export default function MovieWatchlist() {
  const [movies, setMovies] = useState(() => {
    try { const s = localStorage.getItem("mw_movies"); return s ? JSON.parse(s) : SAMPLE_MOVIES; }
    catch { return SAMPLE_MOVIES; }
  });
  const [search, setSearch] = useState("");
  const [filterGenre, setFilterGenre] = useState("All");
  const [filterStatus, setFilterStatus] = useState("All");
  const [sortBy, setSortBy] = useState("createdAt");
  const [modal, setModal] = useState(null);
  const [toast, setToast] = useState(null);

  useEffect(() => {
    try { localStorage.setItem("mw_movies", JSON.stringify(movies)); } catch {}
  }, [movies]);

  const showToast = (msg, color = "#2a9d8f") => {
    setToast({ msg, color });
    setTimeout(() => setToast(null), 2500);
  };

  const handleSave = (form) => {
    if (modal.mode === "edit") {
      setMovies(ms => ms.map(m => m.id === modal.movie.id ? { ...m, ...form } : m));
      showToast("Movie updated!");
    } else {
      setMovies(ms => [...ms, { ...form, id: Date.now().toString(), createdAt: new Date().toISOString() }]);
      showToast("Movie added!");
    }
    setModal(null);
  };

  const handleDelete = (id) => { setMovies(ms => ms.filter(m => m.id !== id)); showToast("Movie removed.", "#e63946"); };
  const handleToggleStatus = (id) => { setMovies(ms => ms.map(m => m.id === id ? { ...m, status: m.status === "Watched" ? "Watchlist" : "Watched" } : m)); };

  const filtered = useMemo(() => movies
    .filter(m => {
      const q = search.toLowerCase();
      return (!q || m.title.toLowerCase().includes(q) || m.director.toLowerCase().includes(q))
        && (filterGenre === "All" || m.genre === filterGenre)
        && (filterStatus === "All" || m.status === filterStatus);
    })
    .sort((a, b) => {
      if (sortBy === "title") return a.title.localeCompare(b.title);
      if (sortBy === "year") return b.releaseYear - a.releaseYear;
      if (sortBy === "rating") return (b.rating || 0) - (a.rating || 0);
      return new Date(b.createdAt) - new Date(a.createdAt);
    }), [movies, search, filterGenre, filterStatus, sortBy]);

  const usedGenres = [...new Set(movies.map(m => m.genre))].sort();
  const inputStyle = { background: "rgba(255,255,255,0.05)", border: "1px solid rgba(255,255,255,0.1)", borderRadius: "8px", padding: "9px 14px", color: "#f0ece3", fontSize: "13px", outline: "none" };

  return (
    <div style={{ minHeight: "100vh", background: "#0a0a16", color: "#f0ece3", fontFamily: "'DM Sans', 'Segoe UI', sans-serif" }}>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;700&family=DM+Sans:wght@400;500;600&display=swap');
        * { box-sizing: border-box; }
        input::placeholder { color: #4a4a6a; }
        select option { background: #1a1a2e; }
        ::-webkit-scrollbar { width: 6px; } ::-webkit-scrollbar-track { background: #0a0a16; } ::-webkit-scrollbar-thumb { background: #2a2a4a; border-radius: 3px; }
        @keyframes fadeUp { from { opacity: 0; transform: translateX(-50%) translateY(12px); } to { opacity: 1; transform: translateX(-50%) translateY(0); } }
      `}</style>
      <header style={{ borderBottom: "1px solid rgba(255,255,255,0.06)", padding: "24px 32px", display: "flex", alignItems: "center", justifyContent: "space-between", gap: "16px", flexWrap: "wrap" }}>
        <div>
          <h1 style={{ margin: 0, fontFamily: "'Playfair Display', serif", fontSize: "28px", background: "linear-gradient(135deg, #e63946 0%, #f4a261 100%)", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent" }}>🎬 MovieWatchlist</h1>
          <p style={{ margin: "2px 0 0", fontSize: "12px", color: "#6a6a7a", letterSpacing: "0.08em" }}>YOUR PERSONAL CINEMA TRACKER</p>
        </div>
        <button onClick={() => setModal({ mode: "add" })} style={{ padding: "11px 22px", borderRadius: "10px", border: "none", cursor: "pointer", background: "linear-gradient(135deg, #e63946, #c1121f)", color: "#fff", fontWeight: 700, fontSize: "14px", boxShadow: "0 4px 20px rgba(230,57,70,0.4)" }}>
          + Add Movie
        </button>
      </header>
      <main style={{ maxWidth: "1200px", margin: "0 auto", padding: "28px 24px", display: "flex", flexDirection: "column", gap: "24px" }}>
        <StatsBar movies={movies} />
        <div style={{ display: "flex", gap: "10px", flexWrap: "wrap" }}>
          <div style={{ position: "relative", flex: "2 1 200px" }}>
            <span style={{ position: "absolute", left: "13px", top: "50%", transform: "translateY(-50%)", color: "#4a4a6a", pointerEvents: "none" }}>⌕</span>
            <input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search by title or director…" style={{ ...inputStyle, paddingLeft: "36px", width: "100%" }} />
          </div>
          <select value={filterGenre} onChange={e => setFilterGenre(e.target.value)} style={{ ...inputStyle, flex: "1 1 120px", cursor: "pointer" }}>
            <option value="All">All Genres</option>
            {usedGenres.map(g => <option key={g} value={g}>{g}</option>)}
          </select>
          <select value={filterStatus} onChange={e => setFilterStatus(e.target.value)} style={{ ...inputStyle, flex: "1 1 120px", cursor: "pointer" }}>
            <option value="All">All Status</option>
            <option value="Watched">Watched</option>
            <option value="Watchlist">Watchlist</option>
          </select>
          <select value={sortBy} onChange={e => setSortBy(e.target.value)} style={{ ...inputStyle, flex: "1 1 120px", cursor: "pointer" }}>
            <option value="createdAt">Recently Added</option>
            <option value="title">Title A–Z</option>
            <option value="year">Newest First</option>
            <option value="rating">Top Rated</option>
          </select>
        </div>
        <div style={{ display: "flex", justifyContent: "space-between" }}>
          <span style={{ fontSize: "13px", color: "#6a6a7a" }}>
            {filtered.length} movie{filtered.length !== 1 ? "s" : ""}
            {(search || filterGenre !== "All" || filterStatus !== "All") && (
              <button onClick={() => { setSearch(""); setFilterGenre("All"); setFilterStatus("All"); }} style={{ marginLeft: "10px", background: "none", border: "none", color: "#e63946", cursor: "pointer", fontSize: "12px" }}>Clear filters ×</button>
            )}
          </span>
        </div>
        {filtered.length === 0 ? (
          <div style={{ textAlign: "center", padding: "64px 20px", color: "#4a4a6a" }}>
            <div style={{ fontSize: "48px" }}>🎞️</div>
            <div style={{ fontFamily: "'Playfair Display', serif", fontSize: "20px", color: "#6a6a7a", marginTop: "12px" }}>No movies found</div>
          </div>
        ) : (
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(280px, 1fr))", gap: "16px" }}>
            {filtered.map(m => <MovieCard key={m.id} movie={m} onEdit={movie => setModal({ mode: "edit", movie })} onDelete={handleDelete} onToggleStatus={handleToggleStatus} />)}
          </div>
        )}
      </main>
      {modal && <MovieModal movie={modal.movie} onSave={handleSave} onClose={() => setModal(null)} />}
      {toast && (
        <div style={{ position: "fixed", bottom: "24px", left: "50%", transform: "translateX(-50%)", background: toast.color, color: "#fff", padding: "12px 24px", borderRadius: "10px", fontSize: "14px", fontWeight: 600, zIndex: 2000, animation: "fadeUp 0.3s ease" }}>
          {toast.msg}
        </div>
      )}
    </div>
  );
}
