Estos son los flujos para la generacion de un contrato que van desde la fase pre contractual a la contractual, tienes que diseñar el versionado de documentos, el saving, uploading, La interfaz con el agente va a ser atraves de openclaw asi que se tiene que diseñar el pipeline para que cumpla con estos procesos

Parte pre contractual
    - Generar el requerimiento tecnico, este es un documento unico del contrato. Como input recibes del usuario la siguiente informacion:
        - Descripcion de la necesidad. Que necesito contratar y para que
        - Objeto del contrato
        - Obligaciones del contrato
        - Perfil que se requiere (ingeniero en sistemas, contador con X años de experiencia).
        - Valor del contrato Total
        - Valor del contrato mensual
        - Plazo del contrato
    - Solicitud de CDP (por ahora mock documento que incluya se solicita CDP) (generar documento al igual es unico para el contrato). Hay hacer una solicitud de certificado de disponibilidad presupuestal el usuario debe insertar los siguientes datos que incluye: Objeto, valor, rubro presupuestal (input manual), fuente de financiación (inversion o funcionamiento) (este campo tambien es manual). Va dirigida al area financiera de cada entidad y la firma el jefe de cada oficina gestora.
    - Estudios previos( es un documento que se genera y es unico para le contrato), se toma el requerimiento tecnico y se fundamenta en base a la ley y a los aspectos tecnicos.
    - Estudios del sector, son estudios financieros por ahora mock (no lo generamos)
    - Certificado de inexestencia o insuficiencia de personal. Justifica la necesidad de más personal (este tambièn es un documento unico del contrato)

Parte contractual. Con todos los documentos generados en la primera parte se proceda a:
 - Invitacion a presentar propuesta (por ahora se genera un documento con la invitacion a futuro se envia un correo electronico).
    - Nombre del futuro contratista
    - Datos del contratista
    - Valor del contrato
    - objecto del contrato
    - Plazo
    - Requisitos para presentar el contrato. Este es un archivo que vas a tener acceso.
    - Se envia por correo al contratista.
 - El contratista nos envia la hoja de vida, basicamente un PDF que contiene todo CV, certifiacados de estudios, laborales, antecedentes, fiscalia, tarjta profesional, cedula, rut, declaraion 2013 de 2019, examen medico ocupacional, certificado bancario, certificado de EPS y pensión.
 - Tomar el requerimiento tecnico y constrastar con la hoja de vida que cumpla con los requerimientos. Expedir certificado de idoneidad (documento unico del contrato) en el que se dice que cumple el contratista y se incluye el checklist de los requerimientos con la informacion del contratista X persona con cedula X cumpliò los requerimientos.
 - Si el cerficado de idoneidad (documento unico del contrato) es positivo se procede a hacer la minuta del contrato que contiene.
    - Se individualiza al contratista
    - Nombre del contratista
    - no de documento de identidad
    - Objecto del contrato
    - Oblidaciones especificas
    - Valor total del contrato
    - Valor mensual
    - Forma de pago (pagaderos en N mensualidad de X monto)
    - Plazo
    - Se espera que ya exista un CDP (cargado manualmente atachado a aeste contrato) para este contrato del cual se toma el número del CDP y toda la información presupuestal que contiene el CDP.
    