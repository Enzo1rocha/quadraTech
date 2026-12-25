import { useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { useLogin } from '../../hooks/useLogin';
import { toApiError } from '../../lib/api';
import { cn } from '../../lib/cn';

export default function Login() {
  const navigate = useNavigate();
  const login = useLogin();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await login.mutateAsync({ email, password });
      navigate('/dashboard');
    } catch (err) {
      setError(toApiError(err).detail);
    }
  };

  const inputClass =
    'w-full rounded-xl border border-slate-200 bg-slate-50 py-3.5 pr-4 pl-11 text-[15px] outline-none transition-all focus:border-primary focus:bg-white focus:ring-3 focus:ring-primary/15';

  return (
    <div className="flex min-h-screen w-full overflow-x-hidden bg-white">
      {/* Esquerda: formulário */}
      <div className="relative flex w-full flex-1 flex-col items-center justify-center p-6 lg:max-w-[50%] lg:p-10">
        <div className="flex w-full max-w-[420px] animate-fade-in flex-col gap-8">
          {/* Logo */}
          <div className="mb-4 flex items-center gap-3 text-2xl font-extrabold text-primary">
            <div className="h-9 w-9 rounded-[10px] bg-gradient-to-br from-primary to-primary-hover" />
            <span>QuadraTech</span>
          </div>

          <div className="flex flex-col gap-2">
            <h1 className="text-[32px] font-extrabold tracking-tight text-text">
              Bem-vindo de volta
            </h1>
            <p className="text-[15px] text-slate-500">
              Insira seus dados para acessar o painel de controle.
            </p>
          </div>

          <form onSubmit={handleSubmit} className="flex flex-col gap-5">
            <div className="flex flex-col gap-2">
              <label className="text-[13px] font-semibold text-slate-600">E-mail</label>
              <div className="relative flex items-center">
                <svg
                  className="absolute left-4 h-5 w-5 text-slate-400"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                >
                  <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z" />
                  <polyline points="22,6 12,13 2,6" />
                </svg>
                <input
                  type="email"
                  placeholder="admin@empresa.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  autoComplete="email"
                  className={inputClass}
                />
              </div>
            </div>

            <div className="flex flex-col gap-2">
              <label className="text-[13px] font-semibold text-slate-600">Senha</label>
              <div className="relative flex items-center">
                <svg
                  className="absolute left-4 h-5 w-5 text-slate-400"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                >
                  <rect x="3" y="11" width="18" height="11" rx="2" ry="2" />
                  <path d="M7 11V7a5 5 0 0 1 10 0v4" />
                </svg>
                <input
                  type="password"
                  placeholder="••••••••"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  autoComplete="current-password"
                  className={inputClass}
                />
              </div>
            </div>

            <div className="-mt-1 flex items-center justify-between">
              <label className="flex cursor-pointer items-center gap-2 text-[13px] text-slate-500">
                <input type="checkbox" className="cursor-pointer accent-primary" />
                Lembrar de mim
              </label>
              <a href="#forgot" className="text-[13px] font-semibold text-primary hover:underline">
                Esqueceu a senha?
              </a>
            </div>

            {error && (
              <div className="rounded-xl border border-danger/30 bg-danger/5 px-4 py-3 text-sm text-danger">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={login.isPending}
              className={cn(
                'mt-2 rounded-xl bg-primary px-4 py-4 text-[15px] font-semibold text-white shadow-[0_4px_15px_rgba(0,86,145,0.25)] transition-all',
                'hover:-translate-y-0.5 hover:shadow-[0_6px_20px_rgba(0,86,145,0.4)]',
                'disabled:cursor-not-allowed disabled:opacity-60 disabled:hover:translate-y-0',
              )}
            >
              {login.isPending ? 'Entrando...' : 'Entrar na Plataforma'}
            </button>
          </form>

          <div className="my-2 flex items-center gap-4 text-xs font-medium text-slate-400">
            <div className="h-px flex-1 bg-slate-200" />
            Ou continue com
            <div className="h-px flex-1 bg-slate-200" />
          </div>

          <div className="flex gap-4">
            <button
              type="button"
              className="flex flex-1 items-center justify-center gap-2.5 rounded-xl border border-slate-200 bg-white px-3 py-3 text-sm font-semibold text-slate-600 transition-all hover:border-slate-300 hover:bg-slate-50"
            >
              <svg className="h-5 w-5" viewBox="0 0 24 24" fill="currentColor">
                <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" fill="#4285F4" />
                <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853" />
                <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" fill="#FBBC05" />
                <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" fill="#EA4335" />
              </svg>
              Google
            </button>
            <button
              type="button"
              className="flex flex-1 items-center justify-center gap-2.5 rounded-xl border border-slate-200 bg-white px-3 py-3 text-sm font-semibold text-slate-600 transition-all hover:border-slate-300 hover:bg-slate-50"
            >
              <svg className="h-5 w-5" viewBox="0 0 24 24" fill="currentColor">
                <path d="M17.05 20.28c-.98.95-2.05.88-3.08.4-1.09-.5-2.08-.48-3.24 0-1.44.62-2.2.44-3.06-.35C2.79 15.25 3.51 7.59 9.05 7.31c1.35.07 2.29.74 3.08.78.78-.04 1.94-.85 3.33-.74 1.14.05 2.53.48 3.42 1.63-2.9 1.68-2.4 5.65.62 6.88-1.03 2.51-2.47 4.39-2.45 4.42zM12.03 7.25c-.15-2.23 1.66-4.07 3.74-4.25.29 2.58-2.34 4.5-3.74 4.25z" />
              </svg>
              Apple
            </button>
          </div>

          <p className="mt-4 text-center text-sm text-slate-500">
            Não tem uma conta?{' '}
            <a href="#register" className="font-semibold text-primary hover:underline">
              Solicite acesso.
            </a>
          </p>
        </div>
      </div>

      {/* Direita: mockup */}
      <div className="relative hidden flex-1 flex-col items-center justify-center overflow-hidden bg-gradient-to-br from-primary to-[#003666] p-10 max-[1080px]:hidden lg:flex">
        <div
          className="pointer-events-none absolute inset-0 opacity-50"
          style={{
            backgroundImage: `
              linear-gradient(rgba(255,255,255,0.05) 1px, transparent 1px),
              linear-gradient(90deg, rgba(255,255,255,0.05) 1px, transparent 1px)
            `,
            backgroundSize: '40px 40px',
          }}
        />

        <div className="relative z-10 w-full max-w-[700px]">
          <div className="mb-10 text-center">
            <h2 className="mb-3 text-[32px] leading-tight font-extrabold text-white">
              Gestão inteligente para
              <br />
              seus espaços esportivos.
            </h2>
            <p className="mx-auto max-w-[500px] text-base leading-relaxed text-white/80">
              O sistema oficial de gestão e agendamento de quadras, turmas e
              materiais da sua instituição.
            </p>
          </div>

          <div className="flex animate-float flex-col gap-5 rounded-2xl bg-slate-50 p-6 shadow-[0_24px_48px_rgba(0,0,0,0.2)]">
            <div className="flex flex-col gap-1">
              <h3 className="text-xl font-bold text-slate-900">Olá, Professor!</h3>
              <p className="text-[13px] text-slate-500">Terça-feira, 24 de Outubro</p>
            </div>

            <div className="grid grid-cols-4 gap-4">
              <div className="flex flex-col gap-2 rounded-xl border border-slate-200 bg-white p-4">
                <span className="text-xs font-medium text-slate-500">Reservas de Hoje</span>
                <strong className="text-2xl font-bold text-slate-900">08</strong>
              </div>
              <div className="flex flex-col gap-2 rounded-xl border border-slate-200 bg-white p-4">
                <span className="text-xs font-medium text-slate-500">Turmas Ativas</span>
                <strong className="text-2xl font-bold text-slate-900">12</strong>
              </div>
              <div className="flex flex-col gap-2 rounded-xl border border-slate-200 bg-white p-4">
                <span className="text-xs font-medium text-slate-500">Quadras Livres</span>
                <strong className="text-2xl font-bold text-slate-900">
                  02 <span className="ml-1 text-sm font-medium">de 04</span>
                </strong>
              </div>
              <div className="flex flex-col gap-2 rounded-xl border border-slate-200 bg-white p-4">
                <span className="text-xs font-medium text-slate-500">Materiais Pendentes</span>
                <strong className="text-2xl font-bold text-red-500">03</strong>
              </div>
            </div>

            <div className="grid grid-cols-[2fr_1fr] gap-4">
              <div className="rounded-xl border border-slate-200 bg-white p-4">
                <div className="mb-4 flex items-center justify-between">
                  <h4 className="text-sm font-bold text-slate-900">Agenda de Aulas</h4>
                </div>

                {[
                  { time: '08:00', end: '09:30', title: 'Futsal - 3º Ano Médio', sub: 'Quadra Poliesportiva • Prof. Carlos', badge: 'Finalizado', bar: 'bg-primary' },
                  { time: '10:00', end: '11:30', title: 'Voleibol - 1º Ano Médio', sub: 'Ginásio Coberto • Prof. Fernando (Você)', badge: 'Em andamento', bar: 'bg-emerald-500' },
                  { time: '14:00', end: '15:30', title: 'Treino Time da Escola', sub: 'Campo de Grama • Prof. Marcos', badge: 'Agendado', bar: 'bg-primary' },
                ].map((a) => (
                  <div
                    key={a.title}
                    className="relative mb-3 flex items-center gap-4 overflow-hidden rounded-lg border border-slate-100 p-3 last:mb-0"
                  >
                    <div className={cn('absolute top-0 bottom-0 left-0 w-1', a.bar)} />
                    <div className="flex min-w-[45px] flex-col text-xs font-semibold text-slate-900">
                      {a.time}
                      <span className="text-[11px] font-normal text-slate-500">{a.end}</span>
                    </div>
                    <div className="flex flex-1 flex-col gap-0.5">
                      <h5 className="text-[13px] font-semibold text-slate-900">{a.title}</h5>
                      <p className="text-xs text-slate-500">{a.sub}</p>
                    </div>
                    <div className="rounded-xl bg-slate-100 px-2.5 py-1 text-[11px] font-medium text-slate-600">
                      {a.badge}
                    </div>
                  </div>
                ))}
              </div>

              <div className="rounded-xl border border-slate-200 bg-white p-4">
                <div className="mb-4 flex items-center justify-between">
                  <h4 className="text-sm font-bold text-slate-900">Avisos Recentes</h4>
                </div>

                <div className="mb-4 flex gap-3">
                  <div className="flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-full bg-amber-100 text-amber-600">
                    <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                      <circle cx="12" cy="12" r="10" />
                      <line x1="12" y1="8" x2="12" y2="12" />
                      <line x1="12" y1="16" x2="12.01" y2="16" />
                    </svg>
                  </div>
                  <div className="flex flex-col gap-0.5">
                    <h5 className="text-xs leading-tight font-semibold text-slate-900">
                      Rede da Quadra 2 rompida
                    </h5>
                    <p className="text-[11px] text-slate-400">Reportado por Prof. Carlos • Há 2h</p>
                  </div>
                </div>

                <div className="mb-4 flex gap-3">
                  <div className="flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-full bg-sky-100 text-sky-600">
                    <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                      <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                      <polyline points="7 10 12 15 17 10" />
                      <line x1="12" y1="15" x2="12" y2="3" />
                    </svg>
                  </div>
                  <div className="flex flex-col gap-0.5">
                    <h5 className="text-xs leading-tight font-semibold text-slate-900">
                      Novas bolas de basquete
                    </h5>
                    <p className="text-[11px] text-slate-400">Diretoria • Hoje às 07:30</p>
                  </div>
                </div>

                <div className="flex gap-3">
                  <div className="flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-full bg-green-100 text-green-700">
                    <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                      <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
                      <polyline points="22 4 12 14.01 9 11.01" />
                    </svg>
                  </div>
                  <div className="flex flex-col gap-0.5">
                    <h5 className="text-xs leading-tight font-semibold text-slate-900">
                      Reserva cancelada
                    </h5>
                    <p className="text-[11px] text-slate-400">Sistema • Ontem</p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}