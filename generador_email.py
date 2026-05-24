# Generador de Email

print('***Bienvenido al sistema de Generador de Email***')
nombre = input('Cual es tu nombre?: ').lower()
apellido = input('cual es tu apellido?: ').lower()

#Generamos el email
email_generado = f'{nombre}.{apellido}@tatamail.com'
#print(email_generado)
print(f'''f
     Tu nuevo email generado por el sistema es:
     {email_generado}
     Felicidades!''')