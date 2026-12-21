 
#import os 
import time 
import subprocess 
from picamera2 import Picamera2 #, Preview 
from datetime import datetime 
import numpy as np 
import cv2 
import requests 
# Import libraries 
from plantcv import plantcv as pcv  
from plantcv.parallel import WorkflowInputs 
 
 
#dir_path = os.path.dirname(os.path.realpath(__file__)) 
dir_path = '/home/recreo/agrh2info' 
     
try:     
    # Crear un objeto, camara, que se utiliza para hacer referencia 
    # al modulo Picamera2 y controlar la camara. 
    with Picamera2() as camara: 
        camara.camera_properties 
 
        # ===================================================  
        #            camara.resolution = (4056,3040) 
        #            camara.framerate = Fraction(1, 2) 
        #            camara.iso = 1 
        #            camara.exposure_mode = 'off' 
        #            camara.awb_mode = 'off' 
        #            camara.awb_gains = (1.8,1.8) 
        # El argumento --gain especifica la ganancia del sistema analogico que se utilizara para la captura. 
        # Se puede deducir ISO a partir de eso multiplicando el valor por 100. 
        # Entonces --gain 1 daria un ISO equivalente a 100. 
        #	camara.awb_gains = (3.3 , 1.5 ) #### Configuracion de ganancia fija (R, B) 
        # 	camera .shutter_speed = 2500 
        # ===================================================  
        # Capturar un solo fotograma de camara desde 
        # una camara Raspberry Pi HQ con su resolucion maxima de 4056x3040px 
        # y un tiempo de exposicion fijo de 10.0ms (que parece ser 
        # el tiempo de exposicion minimo del que es capaz el sensor IMX477) 
        # y una ganancia analogica fija de 1.0. 
        #camara.set_controls({"ExposureTime": 114, "AnalogueGain": 1}) 
        # 
        # camara_config = camara.create_still_configuration({"size":(4056, 3040)}) 
        # camara.configure(camara_config) 
        # camara.set_controls({"ExposureTime": 10000, "AnalogueGain": 1.0}) 
        # La imagen resultante se guarda en Exposure10ms.  
        #camara.capture_file (dir_path + '/image/Exposure10ms%s.png' % timestamp) 

        camara.start()
        
        # Run for a second to get a reasonable "middle" exposure level.
        time.sleep(1)
        metadata = camara.capture_metadata()
        exposure_normal = metadata["ExposureTime"]
        gain = metadata["AnalogueGain"] * metadata["DigitalGain"]
        camara.stop()
        controls = {"ExposureTime": exposure_normal, "AnalogueGain": gain}
        capture_config = camara.create_still_configuration(main={"size": (1024, 768),
                                                                   "format": "RGB888"},
                                                             controls=controls)
        camara.configure(capture_config)
        camara.start()
        normal = camara.capture_array()
        print(camara.capture_metadata()) 
        camara.stop()

        #camara.capture_file(filename1) 
        #camara.stop() 

        # array = camara.capture_array ("main")      
        # TODO Hacer algo con matriz 
        # print(array.shape) 
        # #output = output.reshape( 3040, 4064, 3) 
        # output = matriz.reshape (3040, 4064, 3) 
        # output = output[:3040, :4054, :]
        timestamp = datetime.now().isoformat() 
        filename1 = f"./image/Normal_{timestamp}.jpg"        
        filename2 = filename1
        cv2.imwrite(filename1, normal)        
 
    # =================================================== #  
    # # PROCESAMIENTO DE IMAGEN 
    #  
    # ===================================================          
    # Opciones de entrada/salida 
    args = WorkflowInputs ( 
        #images = ["arabidopsis_tray - copia.jpg"], 
        images = [filename2], 
        names = "image1", 
        result = "_resultados", 
        outdir = ".", 
        writeimg = True, 
        debug = "plot", 
        sample_label = "genotipo" 
        ) 
         
    # Establecer depuracion en el parametro global 
    # pcv.params.debug = args.debug 
 
    # Establecer el tamaño de trazado (predeterminado = 100) 
    pcv.params.dpi = 100 
 
    # Aumente el tamaño y el grosor del texto para que las etiquetas sean mas claras 
    # (es posible que sea necesario modificar el tamaño segun el tamaño de la imagen original) 
    pcv.params.text_size = 10 
    pcv.params.text_thickness = 20 
 
    # ## Leer la imagen de entrada 
    # Entradas: 
    # filename = Archivo de imagen para leer 
    # mode = Como leer en la imagen; ya sea 'native' (predeterminado), 
    # 'rgb', 'grey', 'csv' o 'envi' 
    print("Leer la imagen de entrada")
    img, path, filename = pcv.readimage(filename = args.image1) 
 
    print("Seccion 2: Segmentacion de la planta del fondo e identificacion de los objetos de la planta ") 
    # 
         
    # ## Visualizar espacios de color 
    # 
    # La herramienta de visualizacion convierte la imagen en color en espacios de color HSV y LAB 
    # y muestra los canales en escala de grises en una matriz para que puedan ser 
    # visualizados simultaneamente. La idea es seleccionar un canal que maximice 
    # la diferencia entre la planta y los pixeles del fondo. 
         
    # Entradas: 
    #     rbg_img = imagen original 
    #     original_img = si se incluye la imagen RGB en la pantalla: 
    #                               True (default) or False 
    print("Visualizar espacios de color")
    colorspaces = pcv.visualize.colorspaces (rgb_img = img , original_img = False) 
 
    # ## Convertir la imagen en color a escala de grises 
    # 
    # Convierte la imagen en color de entrada al espacio de color LAB 
    # y devuelve el canal A (verde-magenta) como una imagen en  
    # escala de grises. 
    # Entradas: 
    #   rbg_img = imagen original     
    #   channel = espacio de color deseado ('l', 'a' o 'b') 
    print("Convertir la imagen en color a escala de grises")
    a = pcv.rgb2gray_lab(rgb_img = img, channel = 'a') 
         
    # ## Visualizar la distribucion de valores en escala de grises. 
    # 
    # Se puede utilizar un histograma para visualizar la distribucion de valores. 
    # en una imagen. El histograma puede ayudar en la seleccion de un 
    # valor umbral . Esto NO es util en paralelo, solo mientras se crea un flujo de trabajo. 
    # 
    # Para esta imagen, el pico grande entre 100 y 140 proviene del 
    # pixeles de fondo mas brillantes . El pico mas pequeño entre 80-90 
    # son los pixeles de la planta mas oscuros. 
    print("Visualizar la distribucion de valores en escala de grises")         
    hist = pcv.visualize.histogram( img = a, bins = 25)
    hist.save("./image/histogram_chart.png")

    # ## Umbral de la imagen en escala de grises 
    # 
    # Utilice una funcion de umbral (binaria en este caso) para segmentar la escala de grises 
    # Imagen en pixeles de planta (blanco) y fondo (negro). Utilizando el 
    # histograma arriba, un punto umbral entre 90-110 segmentara el 
    # picos de planta y fondo. Porque las plantas son los pixeles mas oscuros. 
    # en esta imagen, use ` object_type ="dark"` para hacer un umbral inverso. 
     
    # Utilice una función umbral (binaria en este caso) para segmentar la imagen  
    # en escala de grises en píxeles de planta (blancos) y de fondo (negros). Utilizando el  
    # histograma anterior, un punto de umbral entre 90-110 segmentará los  
    # picos de la planta y el fondo. Debido a que las plantas son los píxeles más oscuros  
    # en esta imagen, utilice `object_type="dark"` para hacer un umbral inverso. 
    print("Umbral de la imagen en escala de grises")
    a_thresh = pcv.threshold.binary(gray_img = a, threshold = 100, object_type = 'dark') 
 
    # ## Eliminar el pequeño ruido de fondo 
    # 
    # La umbralizacion es un tipo de segmentación que etiqueta mayoritariamente de blanco los píxeles de las plantas,  
    # pero también etiqueta de blanco pequeñas regiones del fondo. La funcion de relleno elimina 
    # el ruido de "sal" del fondo filtrando las regiones blancas por tamaño. 
    # https://www.lpi.tel.uva.es/~nacho/docencia/ing_ond_1/trabajos_03_04/sonificacion/cabroa_archivos/umbralizacion.html 
    # https://datacarpentry.org/image-processing/07-thresholding.html#:~:text=Thresholding%20is%20a%20type%20of,is%20simply%20black%20and%20white. 
         
    print("Eliminar el pequeno ruido de fondo")          
    a_fill = pcv.fill (bin_img = a_thresh , size = 200) 
         
    print("Seccion 3: Definir una region de interes para cada planta") 
    # 
    # Utilice la herramienta de deteccion automatica de cuadricula para definir una Region de Interes (ROI) para cada maceta 
    # en la bandeja. Cada ROI se asociara posteriormente a una planta. No es necesario que los ROIs 
    # contengan por completo una planta entera, sino que solo debe solapar una 
    # sola planta cada uno. 
         
    rois = pcv.roi.auto_grid (mask = a_fill , nrows = 2, ncols = 3, img = img) 
 
    print("Seccion 4: Crear una mascara etiquetada") 
    # Para poder medir cada planta por separado, en lugar de como un objeto de 
    # Binary large objects (BLOBs) desconectados, debemos crear una mascara etiquetada donde cada planta tenga un 
    # valor de pixel especifico incluso en el caso de hojas desconectadas en la mascara binaria. 
    # https://durham-repository.worktribe.com/output/1413558/blobs-and-curves-object-based-colocalisation-for-plant-cells 
    # 
             
    # Crea una mascara etiquetada , esta funcion funciona de manera muy similar al paso roi.filter anterior 
    labeled_mask, num_plants = pcv.create_labels(mask = a_fill, rois = rois, roi_type = "partial") 
 
    print("Seccion 5: Mide cada planta") 
    # 
         
    shape_img = pcv.analyze.size(img = img , labeled_mask = labeled_mask , n_labels = 6) 

    shape_img = pcv.analyze.color(rgb_img = img , labeled_mask = labeled_mask , n_labels = 6, colorspaces = "HSV") 
         
    filename_shape_image = filename2 + "_shape_image.png"
    shape_img.save(filename_shape_image)

    print("Guardar los resultados") 
    # 
    # 
    # Durante el analisis, las mediciones se almacenan en segundo plano en la clase "salidas". 
    # 
    # Este ejemplo incluye analisis de imagenes para 'area', ' convex_hull_area ', 'solidity', 'perimeter', 'width', 'height', ' long_path_path ', ' center_of_mass ' , ' convex_hull_vertices ', ' object_in_frame ', ' elipse_center ', ' ellipse_major_axis ', ' ellipse_minor_axis ', ' ellipse_angle ', ' ellipse_eccentricity ' mientras se usa ` pcv.analyze.size `. Ademas, tambien informacion sobre rasgos de color. 
    # 
        
    #pcv.outputs.save_results(filename = args.result) 
    pcv.outputs.save_results(filename = filename2 + args.result, outformat="csv") 

# ===================================================  
    #print(filename2)
    rclone_command = ["/usr/bin/rclone", "move", filename2, "gdrive:agrh2info_unap_iquique"]
    subprocess.run(rclone_command, stdout = subprocess.PIPE, stderr = subprocess.PIPE)
    print(timestamp + " --> Imagen movida a Google Drive")
    
    rclone_command = ["/usr/bin/rclone", "move", filename2 + args.result, "gdrive:agrh2info_unap_iquique"]
    subprocess.run(rclone_command, stdout = subprocess.PIPE, stderr = subprocess.PIPE)
    print(timestamp + " --> Resultado imagen movido a Google Drive")

    rclone_command = ["/usr/bin/rclone", "move", filename_shape_image, "gdrive:agrh2info_unap_iquique"]
    subprocess.run(rclone_command, stdout = subprocess.PIPE, stderr = subprocess.PIPE)
    print(timestamp + " --> Analisis imagen movido a Google Drive")


except Exception as e:
    print( "except: "+ str(e))

