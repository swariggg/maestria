import React, { useState, useEffect } from 'react';
import { 
  Upload, 
  Download, 
  CheckCircle, 
  FileText, 
  MessageSquare, 
  Clock, 
  AlertCircle,
  Mail,
  Users
} from 'lucide-react';
import { api } from '../services/api';
import { avisarHenry } from '../components/henry/avisos';
import Badge from '../components/Badge';
import Modal from '../components/Modal';
import { Skeleton, Cargando } from '../components/Skeleton';

export default function EvidencesPage({ user, onIrACurso }) {
  const [activities, setActivities] = useState([]);
  const [selectedAct, setSelectedAct] = useState(null);
  const [applicants, setApplicants] = useState([]);
  const [selectedInscId, setSelectedInscId] = useState(null);
  const [avance, setAvance] = useState(null);
  const [selectedCourseId, setSelectedCourseId] = useState(null);
  const [evidenceData, setEvidenceData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [esperando, setEsperando] = useState(true); // hasta que llegan postulante, cursos, actividades y entrega

  // Modal Subida (Postulante)
  const [showUploadModal, setShowUploadModal] = useState(false);
  const [uploadFile, setUploadFile] = useState(null);
  const [uploadError, setUploadError] = useState(null);
  const [uploading, setUploading] = useState(false);

  // Modal Evaluación (Tutor/Coord)
  const [showEvalModal, setShowEvalModal] = useState(false);
  const [evalVersionId, setEvalVersionId] = useState(null);
  const [evalScore, setEvalScore] = useState('');
  const [evalResult, setEvalResult] = useState('APROBADO');
  const [evalObs, setEvalObs] = useState('');
  const [evalRec, setEvalRec] = useState('');
  const [evalError, setEvalError] = useState(null);
  const [evalMotivo, setEvalMotivo] = useState('');
  const [evalEsRecalificacion, setEvalEsRecalificacion] = useState(false);
  const [criterios, setCriterios] = useState([]);
  const [evalPuntajes, setEvalPuntajes] = useState({});

  const role = user?.rol?.codigo;
  const cursos = avance?.cursos || [];
  const inscripcionCerrada = ['APROBADO', 'NO_APROBADO', 'RETIRADO'].includes(avance?.estado_proceso);
  // El backend decide según el estado de la convocatoria y de la inscripción
  const permiteEntregas = avance ? avance.permite_entregas !== false : true;
  const permiteCalificar = avance ? avance.permite_calificar !== false : true;
  // Califica el tutor del curso; coordinación o administración solo si el curso todavía no tiene tutor
  const cursoSel = cursos.find((c) => c.curso_id === selectedCourseId);
  const puedeCalificarRol = role === 'TUTOR'
    ? cursoSel?.tutor_id === user?.id
    : ['ADMIN', 'COORDINADOR'].includes(role) && !cursoSel?.tutor_id;
  const ultimaVersionId = evidenceData?.versiones?.length ? evidenceData.versiones[evidenceData.versiones.length - 1].id : null;
  const totalRubrica = criterios.reduce((suma, c) => suma + (parseFloat(evalPuntajes[c.id]) || 0), 0);

  // 1. Postulantes visibles según el rol (el postulante solo se ve a sí mismo)
  const loadInitial = async () => {
    try {
      setLoading(true);
      const appList = await api.getApplicants();
      setApplicants(appList);
      if (appList.length > 0) {
        setSelectedInscId(appList[0].id);
      } else setEsperando(false);
    } catch (err) {
      console.error(err);
      setEsperando(false);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadInitial();
  }, []);

  // 2. Cursos asignados a la inscripción seleccionada
  const loadAvance = async (inscId, keepCourse = false) => {
    try {
      const data = await api.getEnrollmentProgress(inscId);
      setAvance(data);
      if (!keepCourse) {
        setSelectedCourseId(data.cursos.length > 0 ? data.cursos[0].curso_id : null);
      }
    } catch (err) {
      console.error(err);
      setAvance(null);
      setSelectedCourseId(null);
      setEsperando(false);
    }
  };

  useEffect(() => {
    if (selectedInscId) loadAvance(selectedInscId);
  }, [selectedInscId]);

  // 3. Actividades del curso seleccionado
  useEffect(() => {
    const loadActivities = async () => {
      if (!selectedCourseId) {
        setActivities([]);
        setSelectedAct(null);
        setEvidenceData(null);
        setEsperando(false);
        return;
      }
      try {
        const actList = await api.getActivities(selectedCourseId);
        setActivities(actList);
        setSelectedAct(actList.length > 0 ? actList[0] : null);
        if (actList.length === 0) { setEvidenceData(null); setEsperando(false); }
      } catch (err) {
        console.error(err);
        setEsperando(false);
      }
    };
    loadActivities();
  }, [selectedCourseId]);

  const loadEvidence = async (actId, inscId) => {
    if (!actId || !inscId) return;
    try {
      const data = await api.getEvidence(actId, inscId);
      setEvidenceData(data);
    } catch (err) {
      console.error(err);
      setEvidenceData(null);
    } finally {
      setEsperando(false);
    }
  };

  useEffect(() => {
    if (selectedAct && selectedInscId) {
      loadEvidence(selectedAct.id, selectedInscId);
    }
  }, [selectedAct, selectedInscId]);

  // Rúbrica de la actividad (si tiene, la nota es la suma de los criterios)
  useEffect(() => {
    if (!selectedAct) { setCriterios([]); return; }
    api.getCriteria(selectedAct.id).then((r) => setCriterios(r.criterios)).catch(() => setCriterios([]));
  }, [selectedAct]);

  // Manejar Subida de Evidencia
  const handleUploadSubmit = async (e) => {
    e.preventDefault();
    if (!uploadFile) return;
    setUploadError(null);
    setUploading(true);

    try {
      const formData = new FormData();
      formData.append('actividad_id', selectedAct.id);
      formData.append('inscripcion_id', selectedInscId);
      formData.append('file', uploadFile);

      await api.uploadEvidence(formData);
      setShowUploadModal(false);
      setUploadFile(null);
      await loadEvidence(selectedAct.id, selectedInscId);
      await loadAvance(selectedInscId, true);
      if (!avisarHenry({ estado: 'celebrando', texto: `¡Recibí tu entrega de «${selectedAct.titulo}»! Tu tutor ya fue avisado.` })) {
        alert('Evidencia cargada con éxito.');
      }
    } catch (err) {
      setUploadError(err.message);
    } finally {
      setUploading(false);
    }
  };

  // Descarga Segura de Archivo
  const handleDownloadFile = async (versionId, originalName) => {
    try {
      const blob = await api.downloadEvidence(versionId);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = originalName;
      document.body.appendChild(a);
      a.click();
      a.remove();
    } catch (err) {
      alert(`Error en descarga: ${err.message}`);
    }
  };

  // Abrir Modal de Calificación
  const handleOpenEval = (version) => {
    setEvalVersionId(version.id);
    setEvalScore(version.evaluacion ? version.evaluacion.puntaje_obtenido : '');
    setEvalResult(version.evaluacion ? version.evaluacion.resultado : 'APROBADO');
    setEvalObs(version.evaluacion ? version.evaluacion.observaciones || '' : '');
    setEvalRec(version.evaluacion ? version.evaluacion.recomendaciones || '' : '');
    setEvalEsRecalificacion(!!version.evaluacion);
    setEvalMotivo('');
    const previos = {};
    (version.evaluacion?.puntajes || []).forEach((p) => { previos[p.criterio_id] = p.puntaje; });
    setEvalPuntajes(previos);
    setEvalError(null);
    setShowEvalModal(true);
  };

  const handleSaveEval = async (e) => {
    e.preventDefault();
    setEvalError(null);
    try {
      await api.evaluateVersion({
        version_id: evalVersionId,
        puntaje_obtenido: criterios.length ? null : parseFloat(evalScore),
        puntajes: criterios.map((c) => ({ criterio_id: c.id, puntaje: parseFloat(evalPuntajes[c.id]) || 0 })),
        motivo_recalificacion: evalEsRecalificacion ? evalMotivo : null,
        resultado: evalResult,
        observaciones: evalObs,
        recomendaciones: evalRec
      });

      setShowEvalModal(false);
      await loadEvidence(selectedAct.id, selectedInscId);
      await loadAvance(selectedInscId, true);
      alert('Calificación y retroalimentación guardadas con éxito.');
    } catch (err) {
      setEvalError(err.message);
    }
  };

  const encabezado = (
    <div style={{ marginBottom: '24px' }}>
      <h1>Gestión de Evidencias y Calificaciones</h1>
      <p style={{ color: 'var(--text-sec)' }}>
        Entrega de archivos, control de versiones y retroalimentación académica.
      </p>
    </div>
  );

  if (loading || esperando) {
    return (
      <div>
        {encabezado}
        <Cargando etiqueta="Cargando evidencias…">
          <div className="card" style={{ marginBottom: '24px', padding: '18px 24px' }}>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '16px' }}>
              {[0, 1, 2].map((i) => (
                <div key={i}><Skeleton w="45%" h={12} style={{ marginBottom: 8 }} /><Skeleton h={44} r={22} /></div>
              ))}
            </div>
          </div>
          <div className="card">
            <Skeleton w="35%" h={20} style={{ marginBottom: 10 }} />
            <Skeleton w="55%" h={12} style={{ marginBottom: 20 }} />
            <Skeleton h={160} r={16} />
          </div>
        </Cargando>
      </div>
    );
  }

  return (
    <div>
      {encabezado}

      {/* Selectores de Contexto */}
      <div className="card" style={{ marginBottom: '24px', padding: '18px 24px' }}>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '16px' }}>
          {['ADMIN', 'COORDINADOR', 'TUTOR'].includes(role) && (
            <div>
              <label className="form-label">Seleccionar Postulante</label>
              <select
                className="form-select"
                value={selectedInscId || ''}
                onChange={(e) => setSelectedInscId(parseInt(e.target.value))}
              >
                {applicants.map((app) => (
                  <option key={app.id} value={app.id}>
                    {app.nombre_completo} ({app.programa_codigo}) - Riesgo {app.nivel_riesgo}
                  </option>
                ))}
              </select>
            </div>
          )}

          <div>
            <label className="form-label">Curso Preparatorio</label>
            <select
              className="form-select"
              value={selectedCourseId || ''}
              onChange={(e) => setSelectedCourseId(parseInt(e.target.value))}
              disabled={cursos.length === 0}
            >
              {cursos.length === 0 && <option value="">Sin cursos asignados</option>}
              {cursos.map((c) => (
                <option key={c.curso_id} value={c.curso_id}>
                  {c.codigo} · {c.nombre}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="form-label">Actividad o Proyecto</label>
            <select
              className="form-select"
              value={selectedAct?.id || ''}
              onChange={(e) => {
                const act = activities.find(a => a.id === parseInt(e.target.value));
                setSelectedAct(act);
              }}
            >
              {activities.length === 0 && <option value="">Sin actividades</option>}
              {activities.map((act) => (
                <option key={act.id} value={act.id}>
                  {act.titulo} ({act.ponderacion} pts)
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Avance del postulante en todos sus cursos */}
      {avance && (
        <div className="card" style={{ marginBottom: '24px', padding: '18px 24px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px', marginBottom: cursos.length > 0 ? '14px' : 0 }}>
            <div>
              <small style={{ color: 'var(--text-sec)', fontWeight: 600 }}>AVANCE GENERAL</small>
              <h3 style={{ marginTop: '2px' }}>
                {avance.porcentaje}% · {avance.actividades_aprobadas} de {avance.total_actividades} actividades aprobadas
              </h3>
            </div>
            <Badge type={avance.estado_proceso} />
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '10px' }}>
            {cursos.map((c) => (
              <div key={c.curso_id} style={{ padding: '10px 14px', borderRadius: '14px', background: 'var(--surface-muted)', border: '1px solid var(--border-light)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px' }}>
                  <strong style={{ fontSize: '0.875rem' }}>{c.codigo}</strong>
                  <Badge type={c.estado_aprobacion} />
                </div>
                <small style={{ color: 'var(--text-sec)' }}>
                  Nota {c.nota_final ?? 0} / mínima {c.nota_minima} · {c.actividades_aprobadas}/{c.total_actividades} aprobadas
                </small>
                {role === 'POSTULANTE' && onIrACurso && (
                  <button type="button" className="btn btn-outline" style={{ marginTop: '8px', padding: '4px 10px', fontSize: '0.8rem' }}
                    onClick={() => onIrACurso(c.curso_id, 'contacto-tutor')}
                    title="Ir a los datos de contacto de tu tutor">
                    <Mail size={13} /> <span>Contactar al tutor</span>
                  </button>
                )}
              </div>
            ))}
          </div>
          {avance.aviso_convocatoria && !inscripcionCerrada && (
            <div className="notice-warning" style={{ marginTop: '14px' }}>
              <AlertCircle size={16} />
              <span>{avance.aviso_convocatoria}</span>
            </div>
          )}
          {avance.documentacion_pendiente && (
            <div className="notice-warning" style={{ marginTop: '14px' }}>
              <AlertCircle size={16} />
              <span>
                La documentación de la inscripción está pendiente. Puede avanzar en los cursos, pero el proceso
                no se aprueba hasta que coordinación confirme los documentos.
              </span>
            </div>
          )}
        </div>
      )}

      {/* Panel Principal de Evidencia */}
      <div className="card">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px', flexWrap: 'wrap', gap: '12px' }}>
          <div>
            <h3>{selectedAct?.titulo || 'Actividad seleccionada'}</h3>
            <small style={{ color: 'var(--text-sec)' }}>
              Vale {selectedAct?.ponderacion} puntos • Formatos: <code>{selectedAct?.extensiones_permitidas}</code> • Límite: {selectedAct ? new Date(selectedAct.fecha_limite).toLocaleDateString() : ''}
            </small>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <Badge type={evidenceData?.estado_entrega || 'PENDIENTE'} />
            
            {role === 'POSTULANTE' && selectedAct && permiteEntregas && evidenceData?.puede_enviar && (
              <button
                className="btn btn-primary"
                onClick={() => { setUploadError(null); setShowUploadModal(true); }}
              >
                <Upload size={16} />
                <span>{evidenceData?.numero_versiones > 0 ? 'Reenviar Corrección' : 'Cargar Evidencia'}</span>
              </button>
            )}
          </div>
        </div>

        {evidenceData?.es_grupal && (
          <div style={{ marginBottom: '16px', padding: '12px 14px', borderRadius: '12px', background: 'var(--surface-muted)', borderLeft: '4px solid var(--color-uide)', fontSize: '0.875rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontWeight: 600 }}>
              <Users size={16} color="var(--color-uide)" /> Actividad grupal
            </div>
            {evidenceData.grupo ? (
              <p style={{ margin: '4px 0 0' }}>
                Grupo «<strong>{evidenceData.grupo.nombre}</strong>»: {evidenceData.grupo.integrantes.join(', ')}.
                {' '}La entrega la hace una sola persona y la nota es para todo el grupo.
              </p>
            ) : role === 'POSTULANTE' ? (
              <p style={{ margin: '4px 0 0' }}>
                Para entregar esta actividad primero debes estar en un grupo del curso.
                {onIrACurso && selectedCourseId && (
                  <button type="button" className="btn btn-outline" style={{ marginLeft: '10px', padding: '4px 10px', fontSize: '0.8rem' }}
                    onClick={() => onIrACurso(selectedCourseId, 'grupos-curso')}>
                    <Users size={13} /> <span>Ir a mis grupos</span>
                  </button>
                )}
              </p>
            ) : (
              <p style={{ margin: '4px 0 0' }}>Este postulante todavía no está en un grupo del curso.</p>
            )}
            {puedeCalificarRol && evidenceData.grupo && (
              <p style={{ margin: '4px 0 0', color: 'var(--text-sec)' }}>
                Al calificar esta entrega, la misma nota y las mismas observaciones se aplican a todos los integrantes del grupo.
              </p>
            )}
          </div>
        )}
        {evidenceData && (
          <div style={{ marginBottom: '16px', fontSize: '0.875rem', color: 'var(--text-sec)' }}>
            Intentos: <strong>{evidenceData.intentos_usados} de {evidenceData.max_intentos}</strong>
            {' '}· Calificados: {evidenceData.intentos_calificados}
            {' '}· Abre: {selectedAct ? new Date(selectedAct.fecha_apertura).toLocaleString() : ''}
            {' '}· Cierra: {selectedAct ? new Date(selectedAct.fecha_limite).toLocaleString() : ''}
            {role === 'POSTULANTE' && evidenceData.motivo_bloqueo && evidenceData.estado_entrega !== 'APROBADO' && (
              <div className="notice-warning" style={{ marginTop: '10px' }}>
                <AlertCircle size={16} />
                <span>{evidenceData.motivo_bloqueo}</span>
              </div>
            )}
          </div>
        )}
        {criterios.length > 0 && (
          <div style={{ marginBottom: '16px', padding: '12px 14px', borderRadius: '12px', background: 'var(--surface-muted)', fontSize: '0.85rem' }}>
            <strong>Rúbrica:</strong> {criterios.map((c) => `${c.criterio} (${c.puntaje_maximo} pts)`).join(' · ')}
          </div>
        )}

        {/* Versiones de Entrega */}
        {(!evidenceData || evidenceData.versiones.length === 0) ? (
          <div style={{ padding: '40px', textAlign: 'center', color: 'var(--text-sec)', background: 'var(--surface-muted)', borderRadius: '16px' }}>
            <FileText size={40} color="var(--text-sec)" style={{ margin: '0 auto 12px' }} />
            <p>No se han registrado versiones entregadas para esta actividad.</p>
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            {evidenceData.versiones.map((v) => (
              <div
                key={v.id}
                style={{
                  border: '1px solid var(--border-light)',
                  borderRadius: '16px',
                  padding: '18px',
                  background: '#FFFFFF'
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '10px' }}>
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <strong>Versión {v.numero_version}</strong>
                      <span style={{ color: 'var(--text-sec)', fontSize: '0.85rem' }}>({(v.tamano_bytes / 1024).toFixed(1)} KB)</span>
                      {v.es_tardia && <Badge type="MEDIO" text="ENTREGA TARDÍA" />}
                    </div>
                    <small style={{ color: 'var(--text-sec)' }}>
                      Archivo: <code>{v.nombre_archivo_original}</code> • Entregado: {new Date(v.fecha_entrega).toLocaleString()}
                    </small>
                  </div>

                  <div style={{ display: 'flex', gap: '10px' }}>
                    <button
                      className="btn btn-outline"
                      style={{ padding: '8px 12px', fontSize: '0.825rem' }}
                      onClick={() => handleDownloadFile(v.id, v.nombre_archivo_original)}
                    >
                      <Download size={14} />
                      <span>Descargar</span>
                    </button>

                    {puedeCalificarRol && permiteCalificar && v.id === ultimaVersionId && (!v.evaluacion || v.evaluacion.evaluador_id === user?.id) && (
                      <button
                        className="btn btn-secondary"
                        style={{ padding: '8px 12px', fontSize: '0.825rem' }}
                        onClick={() => handleOpenEval(v)}
                      >
                        <CheckCircle size={14} />
                        <span>{v.evaluacion ? 'Modificar Calificación' : 'Calificar'}</span>
                      </button>
                    )}
                  </div>
                </div>

                {/* Retroalimentación si existe */}
                {v.evaluacion && (
                  <div style={{
                    marginTop: '14px',
                    padding: '14px',
                    backgroundColor: 'var(--surface-muted)',
                    borderRadius: '12px',
                    borderLeft: `4px solid ${v.evaluacion.resultado === 'APROBADO' ? 'var(--status-success-text)' : 'var(--status-warning-text)'}`
                  }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span style={{ fontWeight: 600 }}>
                        Calificación: {v.evaluacion.puntaje_obtenido} / {selectedAct?.ponderacion} pts
                      </span>
                      <Badge type={v.evaluacion.resultado} />
                    </div>
                    {v.evaluacion.puntajes?.length > 0 && (
                      <p style={{ fontSize: '0.825rem', marginTop: '6px', color: 'var(--text-sec)' }}>
                        {v.evaluacion.puntajes.map((p) => `${p.criterio}: ${p.puntaje}/${p.puntaje_maximo}`).join(' · ')}
                      </p>
                    )}
                    <small style={{ display: 'block', color: 'var(--text-sec)', marginTop: '4px' }}>
                      Calificó {v.evaluacion.evaluador_nombre}
                      {v.evaluacion.motivo_recalificacion && ` · Recalificada: ${v.evaluacion.motivo_recalificacion}`}
                    </small>
                    {v.evaluacion.observaciones && (
                      <p style={{ fontSize: '0.875rem', marginTop: '6px' }}>
                        <strong>Observaciones:</strong> {v.evaluacion.observaciones}
                      </p>
                    )}
                    {v.evaluacion.recomendaciones && (
                      <p style={{ fontSize: '0.875rem', marginTop: '4px', color: 'var(--status-success-text)' }}>
                        <strong>Recomendaciones:</strong> {v.evaluacion.recomendaciones}
                      </p>
                    )}
                    {role === 'POSTULANTE' && onIrACurso && selectedCourseId && (
                      <button type="button" className="btn btn-outline" style={{ marginTop: '10px', padding: '6px 12px' }}
                        onClick={() => onIrACurso(selectedCourseId, 'contacto-tutor')}
                        title="Si tienes dudas o quieres apelar esta calificación, escríbele a tu tutor">
                        <Mail size={15} /> <span>Contactar al tutor sobre esta nota</span>
                      </button>
                    )}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Modal Subida de Evidencia (Postulante) */}
      <Modal
        isOpen={showUploadModal}
        onClose={() => setShowUploadModal(false)}
        title={`Cargar Evidencia: ${selectedAct?.titulo}`}
      >
        {uploadError && (
          <div style={{ background: 'var(--status-danger-bg)', color: 'var(--status-danger-text)', padding: '10px', borderRadius: '8px', marginBottom: '14px', fontSize: '0.875rem' }}>
            {uploadError}
          </div>
        )}
        <form onSubmit={handleUploadSubmit}>
          <div className="form-group">
            <label className="form-label">Seleccionar Archivo ({selectedAct?.extensiones_permitidas})</label>
            <input
              type="file"
              className="form-input"
              onChange={(e) => setUploadFile(e.target.files[0])}
              required
            />
            <small style={{ color: 'var(--text-sec)', marginTop: '4px', display: 'block' }}>
              El archivo se guarda en una carpeta privada del servidor: solo tienen acceso {evidenceData?.es_grupal ? 'tu grupo, ' : 'tú, '}tu tutor, la coordinación y la administración del sistema.
              {evidenceData?.es_grupal && evidenceData.grupo ? ` Se entregará a todo el grupo «${evidenceData.grupo.nombre}».` : ''}
            </small>
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '20px' }}>
            <button type="button" className="btn btn-outline" onClick={() => setShowUploadModal(false)}>
              Cancelar
            </button>
            <button type="submit" className="btn btn-primary" disabled={uploading}>
              {uploading ? 'Cargando y calculando SHA-256...' : 'Confirmar Entrega'}
            </button>
          </div>
        </form>
      </Modal>

      {/* Modal Calificación (Tutor) */}
      <Modal
        isOpen={showEvalModal}
        onClose={() => setShowEvalModal(false)}
        title="Evaluar y Calificar Evidencia"
      >
        {evalError && (
          <div style={{ background: 'var(--status-danger-bg)', color: 'var(--status-danger-text)', padding: '10px', borderRadius: '8px', marginBottom: '14px', fontSize: '0.875rem' }}>
            {evalError}
          </div>
        )}
        <form onSubmit={handleSaveEval}>
          {evidenceData?.es_grupal && evidenceData.grupo && (
            <div className="notice-warning" style={{ marginBottom: '14px' }}>
              <Users size={16} />
              <span>
                Actividad grupal: esta calificación se aplicará a todo el grupo «{evidenceData.grupo.nombre}»
                ({evidenceData.grupo.integrantes.join(', ')}).
              </span>
            </div>
          )}
          {criterios.length > 0 && (
            <div className="form-group">
              <label className="form-label">Puntaje por criterio · Total: {totalRubrica.toFixed(2)} / {selectedAct?.ponderacion}</label>
              {criterios.map((c) => (
                <div key={c.id} style={{ display: 'grid', gridTemplateColumns: '1fr 110px', gap: '10px', alignItems: 'center', marginBottom: '6px' }}>
                  <span style={{ fontSize: '0.875rem' }}>{c.criterio} <small style={{ color: 'var(--text-sec)' }}>(máx. {c.puntaje_maximo})</small></span>
                  <input type="number" step="0.01" min="0" max={c.puntaje_maximo} className="form-input" required
                    value={evalPuntajes[c.id] ?? ''} onChange={(e) => setEvalPuntajes({ ...evalPuntajes, [c.id]: e.target.value })} />
                </div>
              ))}
            </div>
          )}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
            {criterios.length === 0 && (
              <div className="form-group">
                <label className="form-label">Calificación (máximo {selectedAct?.ponderacion} puntos)</label>
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  max={selectedAct?.ponderacion}
                  className="form-input"
                  value={evalScore}
                  onChange={(e) => setEvalScore(e.target.value)}
                  required
                />
              </div>
            )}

            <div className="form-group">
              <label className="form-label">Resultado</label>
              <select className="form-select" value={evalResult} onChange={(e) => setEvalResult(e.target.value)}>
                <option value="APROBADO">Aprobado</option>
                <option value="REQUIERE_CORRECCION">Requiere Corrección</option>
                <option value="RECHAZADO">Rechazado</option>
              </select>
            </div>
          </div>

          {evalEsRecalificacion && (
            <div className="form-group">
              <label className="form-label">Motivo del cambio de calificación *</label>
              <input className="form-input" value={evalMotivo} onChange={(e) => setEvalMotivo(e.target.value)} minLength={5} required
                placeholder="Ej.: error al sumar la rúbrica" />
            </div>
          )}

          <div className="form-group">
            <label className="form-label">Observaciones Académicas</label>
            <textarea
              className="form-textarea"
              rows={2}
              placeholder="Retroalimentación técnica sobre la entrega..."
              value={evalObs}
              onChange={(e) => setEvalObs(e.target.value)}
            />
          </div>

          <div className="form-group">
            <label className="form-label">Recomendaciones para el Postulante</label>
            <textarea
              className="form-textarea"
              rows={2}
              placeholder="Consejos o pautas para futuras actividades..."
              value={evalRec}
              onChange={(e) => setEvalRec(e.target.value)}
            />
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '20px' }}>
            <button type="button" className="btn btn-outline" onClick={() => setShowEvalModal(false)}>
              Cancelar
            </button>
            <button type="submit" className="btn btn-primary">
              Guardar Evaluación
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
