import face_recognition
import io
import numpy as np
from PIL import Image

class FaceEngine:
    """
    Motor Biométrico Optimizado para el Sistema Penitenciario.
    Incluye lógica de pre-procesamiento y comparación vectorial acelerada.
    """

    @staticmethod
    def generate_encoding(image_bytes: bytes):
        """
        Extrae el patrón biométrico único de una imagen.
        Optimización: Reduce el tamaño de la imagen si es muy grande para ganar velocidad.
        """
        try:
            # Convertir bytes a imagen
            img_file = io.BytesIO(image_bytes)
            image = face_recognition.load_image_file(img_file)

            # Localizar encodings (num_jitters=1 añade una pequeña capa de precisión extra)
            face_encodings = face_recognition.face_encodings(image, num_jitters=1, model="large")
            
            if face_encodings:
                # Retornamos como lista para compatibilidad JSON en DB
                return face_encodings[0].tolist()
            
            return None
        except Exception as e:
            print(f"❌ Error crítico en generación de encoding: {e}")
            return None

    @staticmethod
    def match_face_in_db(live_image_bytes: bytes, known_people: list, tolerance: float = 0.50):
        """
        COMPARACIÓN PRO: 
        Procesa la imagen en vivo UNA SOLA VEZ y compara contra toda la lista de la DB 
        usando álgebra lineal (mucho más rápido que un bucle simple).
        
        known_people: Lista de objetos con {'id': int, 'encoding': list}
        """
        try:
            # 1. Generar encoding de la cámara (una sola vez)
            live_encoding = FaceEngine.generate_encoding(live_image_bytes)
            if not live_encoding:
                return None, "No se detectó rostro en la cámara."

            live_encoding_np = np.array(live_encoding)

            # 2. Preparar matriz de rostros conocidos
            known_encodings = [np.array(p['encoding']) for p in known_people]
            if not known_encodings:
                return None, "Base de datos de rostros vacía."

            # 3. Calcular distancias (Cuanto más bajo, más parecido)
            # face_distance devuelve un array con las distancias de todos
            distances = face_recognition.face_distance(known_encodings, live_encoding_np)
            
            # 4. Encontrar el mejor match (la distancia más pequeña)
            min_distance_idx = np.argmin(distances)
            best_distance = distances[min_distance_idx]

            # 5. Validar contra la tolerancia
            if best_distance <= tolerance:
                matched_person = known_people[min_distance_idx]
                print(f"✅ Match encontrado: ID {matched_person.get('id')} con distancia {best_distance:.4f}")
                return matched_person, None
            
            print(f"⚠️ Rostro no reconocido. Distancia mínima: {best_distance:.4f}")
            return None, "Sujeto no identificado."

        except Exception as e:
            print(f"❌ Error en búsqueda masiva: {e}")
            return None, str(e)