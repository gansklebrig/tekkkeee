plugins {
    id("com.android.application")
}

// Die Versionsnummer steht an einer Stelle: in der Datei VERSION im Wurzelordner (z. B. 1.0).
// Auf GitHub hängt der Workflow die Lauf-Nummer an (1.0.17), damit Android jeden Bau als Update erkennt.
val grundVersion = rootProject.file("../VERSION").readText().trim()
val lauf = (System.getenv("TEKK_LAUF") ?: "0").toInt()

android {
    namespace = "de.tekk.maschine"
    compileSdk = 34

    defaultConfig {
        applicationId = "de.tekk.maschine"
        minSdk = 26
        targetSdk = 34
        versionCode = 1000 + lauf
        versionName = "$grundVersion.$lauf"
    }

    // Fester Schlüssel: liegt verschlüsselt im Repo (keystore/tekk.jks.enc) und wird auf GitHub mit dem Secret
    // „secretekk“ entschlüsselt. Fehlt er (z. B. lokal), wird mit dem Debug-Schlüssel signiert – so gebaute
    // APKs lassen sich nicht über die GitHub-Version installieren.
    val schluessel = rootProject.file("keystore/tekk.jks")
    signingConfigs {
        create("tekk") {
            storeFile = schluessel
            storePassword = "tekk-maschine-glut"
            keyAlias = "tekk"
            keyPassword = "tekk-maschine-glut"
        }
    }

    buildTypes {
        debug {
            if (schluessel.exists()) signingConfig = signingConfigs.getByName("tekk")
        }
        release {
            isMinifyEnabled = false
            signingConfig = signingConfigs.getByName(if (schluessel.exists()) "tekk" else "debug")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    androidResources {
        // schon gepackt – nochmal zu packen bringt nichts und kostet beim Laden nur Zeit (bin: das Speicherabbild des Würfels, in sich gepackt).
        // wasm bleibt ungepackt, damit die Web-Ansicht es beim Start ohne Auspacken durchreichen und im Strom übersetzen kann
        // (die APK wird dadurch rund 6 MB größer).
        noCompress += listOf("opus", "zip", "bin", "wasm")
    }

    lint {
        abortOnError = false
        checkReleaseBuilds = false
    }
}

// Keine externen Bibliotheken – nur das Android-Framework. Die App selbst (Oberfläche, Klang-Kern, Würfel, Klänge)
// liegt in app/src/main/assets/www und wird von werkzeug/bauen.py erzeugt.
