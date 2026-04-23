import face_recognition
import io
import numpy as np

class FaceEngine:
    @staticmethod
    def generate_encoding(image_bytes: bytes):
        """
        Recibe los bytes de una imagen y devuelve el primer rostro 
        encontrado convertido en una lista de 128 números.
        """
        try:
            # 1. Convertir los bytes recibidos en un formato que la librería entienda
            image = face_recognition.load_image_file(io.BytesIO(image_bytes))
            
            # 2. Localizar rostros en la imagen
            # Usamos el modelo por defecto (HOG). Para mayor precisión se puede usar 'cnn'
            face_encodings = face_recognition.face_encodings(image)
            
            if len(face_encodings) > 0:
                # Retornamos el primer rostro detectado como una lista (para guardar en JSON/DB)
                return face_encodings[0].tolist()
            
            return None
        except Exception as e:
            print(f"Error en el motor facial: {e}")
            return None

    @staticmethod
    def compare_faces(known_encoding_list: list, face_to_check_bytes: bytes, tolerance: float = 0.55):
        """
        Compara un encoding guardado en la DB contra una nueva imagen de la cámara.
        Tolerance: Menor número = más estricto. 0.6 es el estándar.
        """
        try:
            # 1. Convertir la lista de la DB de vuelta a un array de Numpy
            known_encoding = np.array(known_encoding_list)
            
            # 2. Generar el encoding de la cara que estamos escaneando ahora
            new_face_encoding = FaceEngine.generate_encoding(face_to_check_bytes)
            
            if new_face_encoding:
                # 3. Comparar matemáticamente la distancia entre rostros
                # face_recognition.compare_faces devuelve una lista de booleanos [True/False]
                results = face_recognition.compare_faces(
                    [known_encoding], 
                    np.array(new_face_encoding), 
                    tolerance=tolerance
                )
                return results[0]
            
            return False
        except Exception as e:
            print(f"Error al comparar rostros: {e}")
            return False