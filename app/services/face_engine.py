import face_recognition
import io
import numpy as np
from PIL import Image

class FaceEngine:
    """
    Motor Biométrico Optimizado para Giren Group.
    Implementa comparación vectorial masiva para entornos de alta concurrencia.
    """

    @staticmethod
    def generate_encoding(image_bytes: bytes):
        """
        Extrae el patrón biométrico único (128 dimensiones).
        Se utiliza el modelo 'large' para máxima precisión en el registro inicial del Técnico.
        """
        try:
            img_file = io.BytesIO(image_bytes)
            image = face_recognition.load_image_file(img_file)

            # Localización de rostros con jittering para mayor robustez ante sombras
            face_encodings = face_recognition.face_encodings(image, num_jitters=1, model="large")
            
            if face_encodings:
                return face_encodings[0].tolist()
            
            return None
        except Exception as e:
            print(f"❌ Error crítico en generación de encoding: {e}")
            return None

    @staticmethod
    def match_face_in_db(live_image_bytes: bytes, known_people: list, tolerance: float = 0.50):
        """
        Búsqueda masiva acelerada por NumPy.
        Compara el rostro en vivo contra todos los visitantes/reclusos habilitados.
        """
        try:
            # 1. Procesamiento de imagen en vivo
            live_encoding = FaceEngine.generate_encoding(live_image_bytes)
            if not live_encoding:
                return None, "No se detectó rostro en la cámara."

            live_encoding_np = np.array(live_encoding)

            # 2. Vectorización de la base de datos
            known_encodings = [np.array(p['encoding']) for p in known_people]
            if not known_encodings:
                return None, "Base de datos de rostros vacía."

            # 3. Cálculo de Distancia Euclidiana masiva
            distances = face_recognition.face_distance(known_encodings, live_encoding_np)
            
            # 4. Selección del mejor match
            min_distance_idx = np.argmin(distances)
            best_distance = distances[min_distance_idx]

            # 5. Validación de umbral de seguridad
            if best_distance <= tolerance:
                matched_person = known_people[min_distance_idx]
                return matched_person, None
            
            return None, "Sujeto no identificado."

        except Exception as e:
            print(f"❌ Error en búsqueda masiva: {e}")
            return None, str(e)