package mx.lalo.capa

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import java.math.BigInteger
import java.security.KeyPairGenerator
import java.security.Signature
import java.security.interfaces.RSAPublicKey
import java.util.Base64

class NovedadesTest {
    private val par = KeyPairGenerator.getInstance("RSA").apply { initialize(2048) }.generateKeyPair()
    private val llave = (par.public as RSAPublicKey).modulus
    private val datos = """{"formato":1,"fecha":"2026-12-23","notas":["ñandú"],"android":{"numero":42,"version":"0.42","url":"u","sha256":"s","tam":9}}"""
    private fun sobre(d: String, firma: ByteArray) = org.json.JSONObject().put("datos", d).put("firma", Base64.getEncoder().encodeToString(firma)).toString()
    private val firma = Signature.getInstance("SHA256withRSA").run { initSign(par.private); update(datos.toByteArray()); sign() }
    private val dec = { s: String -> Base64.getDecoder().decode(s) }

    @Test fun acepta() { val p = Novedades.leer(sobre(datos, firma), dec, llave); assertEquals(42, p.numero); assertEquals(listOf("ñandú"), p.notas) }
    @Test fun rechazaCambiada() { assertThrows(Novedades.Falla::class.java) { Novedades.leer(sobre(datos.replace("42", "43"), firma), dec, llave) } }
    @Test fun rechazaOtraLlave() { assertThrows(Novedades.Falla::class.java) { Novedades.leer(sobre(datos, firma), dec) } }
    @Test fun mismaLlaveQueLinux() {
        val py = File("../../novedades/novedades.py").readText()
        val m = Regex("LLAVE = int\\(\"\"\"(.*?)\"\"\"", RegexOption.DOT_MATCHES_ALL).find(py)!!.groupValues[1].replace("\n", "")
        assertTrue(BigInteger(m, 16) == Novedades.LLAVE)
    }
}
