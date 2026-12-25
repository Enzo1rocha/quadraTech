import { NavLink, useNavigate, type NavLinkRenderProps } from 'react-router-dom';
import { useLogout } from '../../hooks/useLogout';
import { useAuth } from '../../contexts/AuthContext';
import { cn } from '../../lib/cn';

interface SidebarProps {
  isOpen: boolean;
  onClose: () => void;
}

const navLinkBase =
  'flex items-center gap-3.5 rounded-xl px-4 py-3 text-[15px] font-medium text-slate-500 transition-all duration-300 hover:text-primary';
const navLinkActive =
  'relative bg-primary/5 font-semibold text-primary before:absolute before:top-[20%] before:left-0 before:h-[60%] before:w-1 before:rounded-r before:bg-primary before:content-[""]';
const iconClass = 'h-5 w-5 stroke-[1.8] transition-transform duration-300';

function NavItem({
  to,
  onClick,
  children,
}: {
  to: string;
  onClick: () => void;
  children: React.ReactNode;
}) {
  return (
    <NavLink
      to={to}
      onClick={onClick}
      className={({ isActive }: NavLinkRenderProps) =>
        cn(navLinkBase, isActive && navLinkActive)
      }
    >
      {children}
    </NavLink>
  );
}

function getInitials(name?: string): string {
  if (!name) return '?';
  return name
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((n) => n[0]?.toUpperCase() ?? '')
    .join('');
}

export function Sidebar({ isOpen, onClose }: SidebarProps) {
  const navigate = useNavigate();
  const { user } = useAuth();
  const logout = useLogout();

  const handleLogout = async () => {
    try {
      await logout.mutateAsync();
    } finally {
      navigate('/');
    }
  };

  return (
    <>
      {/* Overlay mobile */}
      <div
        onClick={onClose}
        className={cn(
          'fixed inset-0 z-[999] bg-black/40 transition-all duration-300 md:hidden',
          isOpen ? 'visible opacity-100' : 'invisible opacity-0',
        )}
      />

      {/* Sidebar */}
      <aside
        className={cn(
          'flex h-screen w-[280px] flex-col border-r border-black/5 bg-surface px-5 pt-8 pb-6 shadow-[1px_0_10px_rgba(0,0,0,0.02)] transition-transform duration-300 ease-[cubic-bezier(0.4,0,0.2,1)]',
          'max-md:fixed max-md:top-0 max-md:left-0 max-md:z-[1000]',
          isOpen ? 'max-md:translate-x-0' : 'max-md:-translate-x-full',
        )}
      >
        {/* Logo */}
        <div className="mb-12 flex items-center justify-between px-3">
          <div className="flex items-center gap-3.5 text-2xl font-extrabold tracking-tight text-primary">
            <div className="h-[34px] w-[34px] rounded-[10px] bg-gradient-to-br from-primary to-primary-hover shadow-[0_4px_10px_rgba(0,86,145,0.2)]" />
            <span>QuadraTech</span>
          </div>
          <button
            onClick={onClose}
            className="flex items-center justify-center bg-transparent p-1 text-text md:hidden"
            aria-label="Fechar menu"
          >
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              width="24"
              height="24"
            >
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        </div>

        {/* Nav principal */}
        <nav className="flex flex-1 flex-col gap-1.5">
          <NavItem to="/dashboard" onClick={onClose}>
            <svg className={iconClass} viewBox="0 0 24 24" fill="none" stroke="currentColor">
              <rect x="3" y="3" width="7" height="7" rx="1" />
              <rect x="14" y="3" width="7" height="7" rx="1" />
              <rect x="14" y="14" width="7" height="7" rx="1" />
              <rect x="3" y="14" width="7" height="7" rx="1" />
            </svg>
            Dashboard
          </NavItem>

          <NavItem to="/nova-reserva" onClick={onClose}>
            <svg className={iconClass} viewBox="0 0 24 24" fill="none" stroke="currentColor">
              <rect x="3" y="4" width="18" height="18" rx="2" ry="2" />
              <line x1="16" y1="2" x2="16" y2="6" />
              <line x1="8" y1="2" x2="8" y2="6" />
              <line x1="3" y1="10" x2="21" y2="10" />
              <line x1="12" y1="14" x2="12" y2="18" />
              <line x1="10" y1="16" x2="14" y2="16" />
            </svg>
            Nova Reserva
          </NavItem>

          <NavItem to="/turmas-materiais" onClick={onClose}>
            <svg className={iconClass} viewBox="0 0 24 24" fill="none" stroke="currentColor">
              <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" />
              <circle cx="9" cy="7" r="4" />
              <path d="M23 21v-2a4 4 0 0 0-3-3.87" />
              <path d="M16 3.13a4 4 0 0 1 0 7.75" />
            </svg>
            Turmas e Materiais
          </NavItem>

          <NavItem to="/historico" onClick={onClose}>
            <svg className={iconClass} viewBox="0 0 24 24" fill="none" stroke="currentColor">
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
              <polyline points="14 2 14 8 20 8" />
              <line x1="16" y1="13" x2="8" y2="13" />
              <line x1="16" y1="17" x2="8" y2="17" />
              <polyline points="10 9 9 9 8 9" />
            </svg>
            Histórico
          </NavItem>

          <NavItem to="/quadras" onClick={onClose}>
            <svg className={iconClass} viewBox="0 0 24 24" fill="none" stroke="currentColor">
              <rect x="3" y="3" width="18" height="18" rx="2" ry="2" />
              <line x1="3" y1="9" x2="21" y2="9" />
              <line x1="9" y1="21" x2="9" y2="9" />
            </svg>
            Quadras e Espaços
          </NavItem>

          <NavItem to="/equipe" onClick={onClose}>
            <svg className={iconClass} viewBox="0 0 24 24" fill="none" stroke="currentColor">
              <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" />
              <circle cx="9" cy="7" r="4" />
              <path d="M23 21v-2a4 4 0 0 0-3-3.87" />
              <path d="M16 3.13a4 4 0 0 1 0 7.75" />
            </svg>
            Equipe e Comunicação
          </NavItem>
        </nav>

        {/* Nav secundário */}
        <nav className="mb-4 flex flex-col gap-1.5">
          <div className="my-5 h-px bg-gradient-to-r from-transparent via-black/[0.06] to-transparent" />

          <NavItem to="/ajuda" onClick={onClose}>
            <svg className={iconClass} viewBox="0 0 24 24" fill="none" stroke="currentColor">
              <circle cx="12" cy="12" r="10" />
              <path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3" />
              <line x1="12" y1="17" x2="12.01" y2="17" />
            </svg>
            Ajuda
          </NavItem>

          <NavItem to="/configuracoes" onClick={onClose}>
            <svg className={iconClass} viewBox="0 0 24 24" fill="none" stroke="currentColor">
              <circle cx="12" cy="12" r="3" />
              <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z" />
            </svg>
            Configurações
          </NavItem>

          <button
            onClick={handleLogout}
            disabled={logout.isPending}
            className="group flex items-center gap-3.5 rounded-xl px-4 py-3 text-left text-[15px] font-medium text-slate-500 transition-all duration-300 hover:text-danger disabled:opacity-60"
          >
            <svg
              className="h-5 w-5 stroke-[1.8] transition-transform duration-300 group-hover:translate-x-[3px]"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
            >
              <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
              <polyline points="16 17 21 12 16 7" />
              <line x1="21" y1="12" x2="9" y2="12" />
            </svg>
            {logout.isPending ? 'Saindo...' : 'Sair do sistema'}
          </button>
        </nav>

        {/* Perfil */}
        <div className="flex cursor-pointer items-center gap-3 rounded-2xl p-2.5 transition-colors hover:bg-black/[0.03]">
          <div className="flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-xl bg-primary/10 text-[15px] font-bold text-primary">
            {getInitials(user?.name)}
          </div>
          <div className="flex flex-col gap-0.5 overflow-hidden">
            <span className="truncate text-sm font-semibold text-text">
              {user?.name ?? '—'}
            </span>
            <span className="truncate text-xs font-normal text-slate-400">
              {user?.email ?? '—'}
            </span>
          </div>
        </div>
      </aside>
    </>
  );
}