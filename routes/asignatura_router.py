from fastapi import APIRouter, HTTPException, status
from app_facultad.models.asignatura import Asignatura, AsignaturaCreateIn, AsignaturaCreateOut, AsignaturaUpdate, ActualizarCreditosPorCursoIn
# en la anterior línea ponemos .asignatura para indicar nombre del archivo donde están los modelos ya que se prescinde de __init__.py para indicarlos.
from app_facultad.routes.deps.db_session import SessionDep
from sqlmodel import Session, select, update

asignaturas_router = APIRouter(prefix="/asignaturas", tags=["Asignatura"])

@asignaturas_router.get("/")
def get_asignaturas(db: SessionDep) -> list[Asignatura]:
    statement = select(Asignatura)
    result = db.exec(statement).all()
    return result

@asignaturas_router.post("/")
def add_asignatura(asignatura: AsignaturaCreateIn, db: SessionDep) -> AsignaturaCreateOut:
    db_asignatura = Asignatura(**asignatura.model_dump())
    db.add(db_asignatura)
    db.commit()
    db.refresh(db_asignatura) # refresca para las sesiones conectadas a esa tabla "Asignatura" un id al propio asignatura como registro en Asignatura.
    return AsignaturaCreateOut(idAsignatura=db_asignatura.idAsignatura)

@asignaturas_router.patch("/{idAsignatura}", response_model=Asignatura)
def update_asignatura(idAsignatura: str, asignatura_data: AsignaturaUpdate, db: SessionDep) -> Asignatura:
    # 1. Buscar el asignatura en MariaDB usando la PK (idAsignatura)
    db_asignatura = db.get(Asignatura, idAsignatura)
    if not db_asignatura:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"El asignatura con ID {idAsignatura} no existe."
        )
    
    # 2. Extraer SOLO los datos explícitamente enviados por el cliente.
    # Exclude_unset evita que los campos no enviados se conviertan en None.
    update_dict = asignatura_data.model_dump(exclude_unset=True)
    
    # 3. Actualizar dinámicamente los atributos del objeto de la BD
    for key, value in update_dict.items():
        setattr(db_asignatura, key, value)
    
    # 4. Confirmar y guardar la transacción masiva parcial en MariaDB
    db.add(db_asignatura)
    db.commit()
    db.refresh(db_asignatura)
    
    # 5. Retornar el objeto ya actualizado (cumpliendo con response_model=Asignatura)
    return db_asignatura


@asignaturas_router.put("/{idAsignatura}", response_model=Asignatura)
def update_asignatura_complete(idAsignatura: str, asignatura_data: AsignaturaCreateIn, db: SessionDep) -> Asignatura:
    # 1. Buscar el asignatura existente en MariaDB usando la PK (idAsignatura)
    db_asignatura = db.get(Asignatura, idAsignatura)
    if not db_asignatura:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"El asignatura con ID {idAsignatura} no existe."
        )
    
    # 2. Extraer TODOS los campos del modelo de entrada.
    # Al no usar 'exclude_unset=True', Pydantic volcará todos los atributos requeridos
    # por AsignaturaCreateIn (nombreDescriptivo y nAsignaturas).
    update_dict = asignatura_data.model_dump()
    
    # 3. Reemplazar por completo los atributos del objeto de la BD
    for key, value in update_dict.items():
        setattr(db_asignatura, key, value)
    
    # 4. Confirmar y persistir el reemplazo completo en MariaDB
    db.add(db_asignatura)
    db.commit()
    db.refresh(db_asignatura)
    
    # 5. Retornar el objeto con su nuevo estado completo
    return db_asignatura

@asignaturas_router.delete("/{idAsignatura}")
def delete_asignatura(
    idAsignatura: str,
    db: SessionDep
) -> AsignaturaCreateOut:
    """ Borramos por idAsignatura """
    db_asignatura = db.get(Asignatura, idAsignatura)
    if db_asignatura is None:
        raise HTTPException(status_code=404,detail="Asignatura no encontrado")
    db.delete(db_asignatura)
    db.commit()
    # 5. Devolvemos la respuesta
    #return AsignaturaCreateOut(idAsignatura=db_asignatura.idAsignatura, nombreDescriptivo=db_asignatura.nombreDescriptivo,nAsignaturas=db_asignatura.nAsignaturas)
    return db_asignatura

@asignaturas_router.patch(
    "/actualizar-creditos-por-curso", 
    status_code=status.HTTP_200_OK
)
def actualizar_creditos_por_curso(
    datos: ActualizarCreditosPorCursoIn, 
    db: SessionDep
):
    """
    Actualiza de forma masiva los créditos de todas las asignaturas 
    que pertenezcan al curso especificado.
    """
    # 1. Construir la consulta de actualización masiva (Bulk Update)
    # Revisa si en tu modelo Asignatura el campo se llama 'idCurso' y 'creditos'
    stmt = (
        update(Asignatura)
        .where(Asignatura.idCurso == datos.idCurso)
        .values(creditos=datos.nuevos_creditos)
    )
    
    # 2. Ejecutar la instrucción directa en la Base de Datos
    resultado = db.exec(stmt)
    
    # 3. Guardar los cambios de la transacción
    db.commit()
    
    # rowcount nos dice cuántas filas se modificaron en la base de datos
    filas_afectadas = resultado.rowcount
    
    # 4. Validar si se encontró alguna asignatura para ese curso
    if filas_afectadas == 0:
        raise HTTPException(
            status_code=404, 
            detail=f"No se encontraron asignaturas asociadas al curso '{datos.idCurso}'."
        )
        
    # 5. Devolver confirmación limpia al cliente
    return {
        "mensaje": "Actualización masiva completada con éxito.",
        "idCurso": datos.idCurso,
        "nuevos_creditos": datos.nuevos_creditos,
        "asignaturas_actualizadas": filas_afectadas
    }