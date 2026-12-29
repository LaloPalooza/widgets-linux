import java.util.Properties

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}

// Firma: android/firma.properties (fuera de git) apunta a la llave; sin ella se firma con la de depuración.
val firma = Properties().apply {
    val f = rootProject.file("firma.properties")
    if (f.exists()) f.inputStream().use { load(it) }
}

android {
    namespace = "mx.lalo.capa"
    compileSdk = 35
    defaultConfig {
        applicationId = "mx.lalo.capa"
        minSdk = 26
        targetSdk = 35
        versionCode = (System.getenv("CAPA_VERSION_CODE") ?: "1").toInt()
        // CAPA_NOVEDADES solo se pone al compilar un APK de prueba contra una lista local (nunca el de dist/)
        val lista = System.getenv("CAPA_NOVEDADES")
        buildConfigField("String", "NOVEDADES", "\"${lista ?: "https://raw.githubusercontent.com/LaloPalooza/widgets-linux/lalo/ligera/dist/novedades.json"}\"")
        manifestPlaceholders["pruebaLocal"] = (lista != null).toString()
        versionName = System.getenv("CAPA_VERSION") ?: "0.1"
    }
    signingConfigs {
        if (firma.getProperty("archivo") != null) create("lalo") {
            storeFile = file(firma.getProperty("archivo"))
            storePassword = firma.getProperty("clave")
            keyAlias = firma.getProperty("alias")
            keyPassword = firma.getProperty("clave")
        }
    }
    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
            signingConfig = signingConfigs.findByName("lalo") ?: signingConfigs.getByName("debug")
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
    buildFeatures { compose = true; buildConfig = true }
    // Comida y adornos de la mascota: el mismo archivo que usa Linux
    sourceSets["main"].assets.srcDir("../../mascota/compartido")
    sourceSets["main"].assets.srcDir("../../seguridad")
    // Fondos animados: los mismos shaders que Linux (los .qsb compilados para Qt no sirven aquí)
    sourceSets["main"].assets.srcDir("../../fondos-app/shaders")
    androidResources { ignoreAssetsPattern = "!*.qsb:!*.py:!__pycache__" }
}

dependencies {
    val bom = platform("androidx.compose:compose-bom:2024.12.01")
    implementation(bom)
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.foundation:foundation")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.material:material-icons-extended")
    implementation("androidx.activity:activity-compose:1.9.3")
    implementation("androidx.core:core-ktx:1.15.0")
    implementation("androidx.lifecycle:lifecycle-runtime-compose:2.8.7")
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.json:json:20240303")
}
