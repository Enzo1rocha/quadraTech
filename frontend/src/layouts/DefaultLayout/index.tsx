import { useState } from 'react';
import { Outlet } from 'react-router-dom';
import { Sidebar } from '../../components/Sidebar';

export function DefaultLayout() {
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-background">
      <Sidebar
        isOpen={isSidebarOpen}
        onClose={() => setIsSidebarOpen(false)}
      />

      <div className="flex h-screen flex-1 flex-col overflow-hidden">
        {/* Header mobile */}
        <header className="hidden items-center justify-between border-b border-black/5 bg-surface px-5 py-4 max-md:flex">
          <div className="flex items-center gap-2.5 text-xl font-extrabold text-primary">
            <div className="h-7 w-7 rounded-lg bg-gradient-to-br from-primary to-primary-hover" />
            <span>QuadraTech</span>
          </div>
          <button
            onClick={() => setIsSidebarOpen(true)}
            className="flex items-center justify-center bg-transparent p-1 text-text"
            aria-label="Abrir menu"
          >
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              width="26"
              height="26"
            >
              <line x1="3" y1="12" x2="21" y2="12" />
              <line x1="3" y1="6" x2="21" y2="6" />
              <line x1="3" y1="18" x2="21" y2="18" />
            </svg>
          </button>
        </header>

        <main className="flex-1 overflow-y-auto p-10 max-md:p-5">
          <Outlet />
        </main>
      </div>
    </div>
  );
}