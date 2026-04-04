import React, { useState } from 'react';
import { User, Lock, ChevronRight, Zap } from 'lucide-react';

const Login = ({ onLoginSuccess }) => {
  const [formData, setFormData] = useState({ username: '', password: '' });
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");

  const API_URL = "http://localhost:8000/api";

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsLoading(true);
    setError("");

    try {
      const details = {
        'username': formData.username,
        'password': formData.password,
        'grant_type': 'password'
      };
      const formBody = Object.keys(details).map(key => encodeURIComponent(key) + '=' + encodeURIComponent(details[key])).join('&');
      
      const res = await fetch(`${API_URL}/auth/token`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: formBody
      });

      if (res.ok) {
        const data = await res.json();
        localStorage.setItem('token', data.access_token);
        localStorage.setItem('user', JSON.stringify(data.user));
        onLoginSuccess(data.user);
      } else {
        setError("Invalid credentials or server error.");
      }
    } catch (err) {
      setError("Network error. Ensure the backend is running on port 8000.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#020617] flex flex-col items-center justify-start py-8 px-6 relative overflow-y-auto font-sans scrollbar-hide">
      {/* Background Atmosphere */}
      <div className="absolute top-0 left-0 w-full h-[300px] bg-gradient-to-b from-indigo-500/5 to-transparent pointer-events-none" />
      <div className="absolute top-[-5%] right-[-5%] w-[40%] h-[40%] rounded-full bg-accent/5 blur-[120px]" />

      <div className="w-full max-w-full z-10 flex flex-col items-center overflow-visible">
        {/* Logo & Title Section - Full-Width Priority to Prevent Wrapping / Clipping */}
        <div className="text-center w-full animate-in fade-in slide-in-from-top-6 duration-1000 overflow-visible px-4">
          <div className="flex justify-center mb-8 overflow-visible">
            <div className="p-0.5 rounded-[2.8rem] bg-slate-900/40 backdrop-blur-xl border border-white/10 shadow-2xl overflow-hidden shadow-accent/5 hover:scale-105 transition-transform duration-700">
               <div className="w-28 h-28 flex items-center justify-center">
                 <img 
                   src="/logo.png" 
                   alt="Logo" 
                   className="w-24 h-24 object-contain"
                   onError={(e) => { 
                     e.target.style.display = 'none';
                     e.target.parentNode.innerHTML = '<div class="text-accent ring-2 ring-accent/20 p-2 rounded-full"><Zap size={48} /></div>';
                   }}
                 />
               </div>
            </div>
          </div>
          
          <h1 className="font-heading font-black tracking-tight uppercase italic leading-none mb-14 text-center overflow-visible w-full whitespace-nowrap">
            <span 
              className="inline-block bg-gradient-to-r from-[#D4AF37] via-[#F9E4B7] to-[#D4AF37] bg-clip-text text-transparent drop-shadow-md pr-12"
              style={{ fontSize: 'clamp(1.5rem, 4.5vw, 3.5rem)', display: 'inline-block', boxDecorationBreak: 'clone', WebkitBoxDecorationBreak: 'clone' }}
            >
              Personal Knowledge AI
            </span>
          </h1>
        </div>

        {/* Login Form Card - Managed as a separate sub-container for focus */}
        <div className="w-full max-w-sm glass border border-white/10 rounded-[2.5rem] p-8 shadow-2xl backdrop-blur-3xl relative overflow-hidden bg-slate-900/10 animate-in fade-in slide-in-from-bottom-6 duration-1000">
           <div className="absolute top-0 right-0 w-24 h-24 bg-accent/5 blur-3xl rounded-full translate-x-1/2 -translate-y-1/2" />
           
           <div className="mb-8 flex items-center justify-between">
              <div>
                <h2 className="text-sm font-black text-white/90 tracking-tight uppercase italic">
                  Login Credentials
                </h2>
                <div className="h-0.5 w-8 bg-accent rounded-full mt-1.5 opacity-60" />
              </div>
              <Zap size={14} className="text-accent/50" />
           </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            {error && (
              <div className="px-4 py-3 rounded-xl bg-red-400/10 border border-red-400/20 text-red-400 text-[10px] font-bold animate-in bounce-in duration-300 flex items-center gap-2">
                <div className="w-1.5 h-1.5 rounded-full bg-red-400 shrink-0" />
                {error}
              </div>
            )}

            <div className="space-y-3">
              <div className="relative group">
                <div className="absolute inset-y-0 left-0 pl-4.5 flex items-center pointer-events-none text-slate-500 group-focus-within:text-accent transition-colors">
                  <User size={16} />
                </div>
                <input 
                  type="text" 
                  placeholder="Username or Email ID" 
                  className="w-full bg-slate-950/40 border border-white/5 rounded-xl py-4 pl-12 pr-4 text-xs text-white focus:outline-none focus:ring-1 focus:ring-accent/40 transition-all placeholder:text-white/20 focus:bg-slate-950"
                  value={formData.username}
                  onChange={(e) => setFormData({...formData, username: e.target.value})}
                  required
                />
              </div>

              <div className="relative group">
                <div className="absolute inset-y-0 left-0 pl-4.5 flex items-center pointer-events-none text-slate-500 group-focus-within:text-accent transition-colors">
                  <Lock size={16} />
                </div>
                <input 
                  type="password" 
                  placeholder="Password or Security Key" 
                  className="w-full bg-slate-950/40 border border-white/5 rounded-xl py-4 pl-12 pr-4 text-xs text-white focus:outline-none focus:ring-1 focus:ring-accent/40 transition-all placeholder:text-white/20 focus:bg-slate-950"
                  value={formData.password}
                  onChange={(e) => setFormData({...formData, password: e.target.value})}
                  required
                />
              </div>
            </div>

            <button 
              type="submit" 
              disabled={isLoading}
              className="w-full bg-gradient-to-r from-accent to-indigo-600 py-4 rounded-xl font-black text-white text-xs shadow-lg shadow-accent/10 hover:shadow-accent/20 active:scale-[0.98] transition-all flex items-center justify-center gap-2 group disabled:opacity-50 mt-4"
            >
              {isLoading ? (
                <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              ) : (
                <>
                  <span>Login</span>
                  <ChevronRight size={14} className="group-hover:translate-x-0.5 transition-transform" />
                </>
              )}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};

export default Login;
