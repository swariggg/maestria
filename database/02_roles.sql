-- ============================================================================
-- APP - Maestría: datos mínimos para un servidor real (sin usuarios ni datos de prueba)
-- Solo crea los 4 roles. El primer administrador se crea después con:
--   docker compose exec backend python -m app.crear_admin
-- ============================================================================

USE app_maestria;
GO

IF NOT EXISTS (SELECT 1 FROM roles WHERE codigo = 'ADMIN')
BEGIN
    INSERT INTO roles (codigo, nombre, descripcion) VALUES
    ('ADMIN', 'Administrador Global', N'Control total administrativo, gestión de usuarios, auditoría y parámetros globales'),
    ('COORDINADOR', 'Coordinador de Programa', N'Gestión exclusiva de sus programas asignados, convocatorias, cursos, actividades y asignación de tutores'),
    ('TUTOR', N'Tutor Académico', N'Seguimiento y evaluación exclusiva de los postulantes que le han sido asignados'),
    ('POSTULANTE', N'Postulante a Maestría', 'Acceso a sus cursos asignados, entrega de evidencias, consulta de avance y notificaciones');
END
GO

PRINT N'Roles listos. Falta crear el primer administrador.';
GO
