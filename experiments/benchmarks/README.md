# Corpus inicial

Se evalúa un módulo por ejecución. El conjunto incluye seis conversiones públicas en colorsys, cinco funciones públicas de textwrap y tres funciones propias de enteros (14 objetivos públicos). Los auxiliares y TextWrapper también forman parte del denominador de cobertura de su módulo. Los contratos del catálogo se entregan al modelo.

colorsys.py y textwrap.py son copias íntegras de Lib/ de CPython v3.11.11, commit d03b868578a29d9d64f829459b584eed48862056, bajo la licencia incluida. No se incorpora la suite original al prompt. Los módulos tienen ramas, bucles y manejo de entradas muy distintos. El piloto propio se analiza por separado.

[Fuentes de CPython](https://github.com/python/cpython/tree/d03b868578a29d9d64f829459b584eed48862056/Lib)
