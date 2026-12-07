import React, { useState, useEffect } from 'react';
import Header from './components/Header';
import Sidebar from './components/Sidebar';
import LoginPage from './pages/LoginPage';
import DashboardPage from './pages/DashboardPage';
import ApplicantsPage from './pages/ApplicantsPage';
import CoursesPage from './pages/CoursesPage';
import EvidencesPage from './pages/EvidencesPage';
import ReportsPage from './pages/ReportsPage';
import AuditPage from './pages/AuditPage';
import AlertsPage from './pages/AlertsPage';
import ProfilePage from './pages/ProfilePage';
import ConfigPage from './pages/ConfigPage';
import UsersPage from './pages/UsersPage';
import RegisterPage from './pages/RegisterPage';
import EnrollmentPage from './pages/EnrollmentPage';
import ChangePasswordPage from './pages/ChangePasswordPage';
import CertificatesPage from './pages/CertificatesPage';
import BoardPage from './pages/BoardPage';
import ActividadPage from './pages/ActividadPage';
import LegalPage, { PieLegal, PAGINAS_LEGALES } from './pages/LegalPages';
import { activarEtiquetasAccesibles } from './utils/etiquetas';
import { api } from './services/api';
import useScrollReveal from './components/visual/useScrollReveal';
import HenryCompanero from './components/henry/HenryCompanero';

export default function App() {
  const [user, setUser] = useState(null);
  const [activeTab, setActiveTab] = useState('dashboard');
  const [loading, setLoading] = useState(true);
  const [showRegister, setShowRegister] = useState(false);
  const [legal, setLegal] = useState(null); // página informativa abierta antes de iniciar sesión
  const [cursoDestino, setCursoDestino] = useState(null); // { cursoId, seccion }: curso y parte de Mis cursos a la que va el postulante

  // Animación de entrada de tarjetas al cambiar de sección o al bajar
  useScrollReveal('.page-body', [activeTab, user?.id, loading]);
  useEffect(() => { if (activeTab !== 'courses') setCursoDestino(null); }, [activeTab]);
  // Une cada etiqueta con su campo para lectores de pantalla (ver utils/etiquetas.js)
  useEffect(() => activarEtiquetasAccesibles(), []);
  const irLegal = (id) => (user ? setActiveTab(id) : setLegal(id));

  // La flecha "atrás" del navegador regresa a la pantalla anterior de la app (no hay router: cada pestaña es un paso del historial)
  useEffect(() => {
    if (!window.history.state?.tab) window.history.replaceState({ tab: activeTab }, '');
    const alRetroceder = (e) => setActiveTab(e.state?.tab || 'dashboard');
    window.addEventListener('popstate', alRetroceder);
    return () => window.removeEventListener('popstate', alRetroceder);
  }, []);
  useEffect(() => {
    if (window.history.state?.tab !== activeTab) window.history.pushState({ tab: activeTab }, '');
  }, [activeTab]);
  // Lleva a una parte de Mis cursos: el contacto del tutor o los grupos
  const irACurso = (cursoId, seccion) => { setCursoDestino({ cursoId, seccion }); setActiveTab('courses'); };
  // Abre la página de una actividad (con su detalle y la entrega) desde el dashboard u otra pantalla
  const [actividadDestino, setActividadDestino] = useState(null); // { cursoId, actividadId, inscripcionId, curso, desde }
  const abrirActividad = (destino) => { setActividadDestino({ ...destino, desde: activeTab }); setActiveTab('actividad'); };
  const volverDeActividad = () => window.history.back();
  const NOMBRE_PANTALLA = { dashboard: 'al Dashboard', board: 'a Mis actividades', courses: 'a Mis cursos' };

  useEffect(() => {
    const checkAuth = async () => {
      const storedUser = localStorage.getItem('user');
      if (storedUser) {
        try {
          setUser(JSON.parse(storedUser));
        } catch {
          localStorage.removeItem('user');
        }
      }

      // Validar sesión contra el backend
      try {
        const me = await api.getMe();
        setUser(me);
        localStorage.setItem('user', JSON.stringify(me));
      } catch {
        setUser(null);
        localStorage.removeItem('user');
        localStorage.removeItem('access_token');
      } finally {
        setLoading(false);
      }
    };

    checkAuth();
  }, []);

  const handleLogout = async () => {
    try {
      await api.logout();
    } catch (err) {
      console.error(err);
    } finally {
      localStorage.removeItem('user');
      localStorage.removeItem('access_token');
      setUser(null);
      setActiveTab('dashboard');
    }
  };

  if (loading) {
    return (
      <div className="splash">
        <img src="/uide-isotipo.svg" alt="" className="splash-mark" />
        <h2>APP - Maestría</h2>
        <small>Universidad Internacional del Ecuador</small>
        <span className="splash-bar" aria-hidden="true" />
      </div>
    );
  }

  if (!user) {
    if (legal) {
      return (
        <div className="app-container">
          <main id="contenido" className="page-body" tabIndex={-1}>
            <LegalPage pagina={legal} onIr={setLegal} onVolver={() => setLegal(null)} textoVolver="Volver al inicio de sesión" />
          </main>
          <PieLegal onIr={setLegal} />
        </div>
      );
    }
    if (showRegister) {
      return (
        <>
          <main id="contenido">
            <RegisterPage
              onRegistered={(newUser) => {
                setShowRegister(false);
                setUser(newUser);
                setActiveTab('enrollment');
              }}
              onBack={() => setShowRegister(false)}
            />
          </main>
          <PieLegal onIr={irLegal} />
        </>
      );
    }
    return (
      <>
        <main id="contenido">
          <LoginPage
            onLoginSuccess={(loggedInUser) => setUser(loggedInUser)}
            onShowRegister={() => setShowRegister(true)}
          />
        </main>
        <PieLegal onIr={irLegal} className="sobre-foto" />
      </>
    );
  }

  // Cuenta creada o restablecida por el administrador: primero cambia la contraseña
  if (user.debe_cambiar_password) {
    return (
      <>
        <main id="contenido">
          <ChangePasswordPage
            user={user}
            onChanged={() => {
              const actualizado = { ...user, debe_cambiar_password: false };
              localStorage.setItem('user', JSON.stringify(actualizado));
              setUser(actualizado);
            }}
            onLogout={handleLogout}
          />
        </main>
        <PieLegal onIr={irLegal} />
      </>
    );
  }

  return (
    <div className="app-container">
      <a href="#contenido" className="saltar-contenido"
        onClick={(e) => { e.preventDefault(); document.getElementById('contenido')?.focus(); }}>Saltar al contenido</a>
      <div className="topbar">
        <Header user={user} onLogout={handleLogout} onNavigate={setActiveTab} />
        {/* La página de una actividad deja marcada la opción desde la que se abrió */}
        <Sidebar user={user} activeTab={activeTab === 'actividad' ? (actividadDestino?.desde || 'dashboard') : activeTab} setActiveTab={setActiveTab} />
      </div>
      <main id="contenido" tabIndex={-1} className="page-body page-enter" key={activeTab}>
        {activeTab === 'dashboard' && <DashboardPage user={user} onNavigate={setActiveTab} onAbrirActividad={abrirActividad} />}
        {activeTab === 'actividad' && actividadDestino && (
          <ActividadPage destino={actividadDestino} volverA={NOMBRE_PANTALLA[actividadDestino.desde] || 'al Dashboard'}
            onVolver={volverDeActividad} onIrACurso={irACurso} />
        )}
        {activeTab === 'enrollment' && <EnrollmentPage />}
        {activeTab === 'applicants' && <ApplicantsPage user={user} />}
        {activeTab === 'courses' && <CoursesPage user={user} destino={cursoDestino} />}
        {activeTab === 'board' && <BoardPage onNavigate={setActiveTab} onIrACurso={irACurso} />}
        {activeTab === 'evidences' && user.rol?.codigo !== 'POSTULANTE' && <EvidencesPage user={user} />}
        {activeTab === 'certificates' && <CertificatesPage user={user} />}
        {activeTab === 'reports' && <ReportsPage user={user} />}
        {activeTab === 'profile' && <ProfilePage user={user} />}
        {activeTab === 'alerts' && <AlertsPage user={user} />}
        {activeTab === 'config' && <ConfigPage />}
        {activeTab === 'users' && <UsersPage user={user} />}
        {activeTab === 'audit' && <AuditPage user={user} />}
        {PAGINAS_LEGALES.includes(activeTab) && (
          <LegalPage pagina={activeTab} onIr={setActiveTab} onVolver={() => window.history.back()} />
        )}
      </main>
      <PieLegal onIr={setActiveTab} />
      {['POSTULANTE', 'TUTOR', 'COORDINADOR'].includes(user.rol?.codigo) && (
        <HenryCompanero rol={user.rol.codigo} activeTab={activeTab} onNavigate={setActiveTab} />
      )}
    </div>
  );
}
