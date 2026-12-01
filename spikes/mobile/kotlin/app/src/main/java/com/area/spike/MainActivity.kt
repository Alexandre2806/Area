package com.area.spike

import android.content.Intent
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

class MainActivity : ComponentActivity() {
    // Code reçu par le deep link area://oauth/callback?code=…
    private var oauthCode by mutableStateOf<String?>(null)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        readOauthCode(intent)
        setContent { MaterialTheme { PingScreen(oauthCode) } }
    }

    // L'app est déjà ouverte (launchMode singleTask) : le navigateur la rappelle ici.
    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        readOauthCode(intent)
    }

    private fun readOauthCode(intent: Intent?) {
        intent?.data?.getQueryParameter("code")?.let { oauthCode = it }
    }
}

@androidx.compose.runtime.Composable
fun PingScreen(oauthCode: String?) {
    var address by androidx.compose.runtime.remember { mutableStateOf("http://10.0.2.2:8080") }
    var status by androidx.compose.runtime.remember { mutableStateOf("") }
    val scope = rememberCoroutineScope()

    Column(Modifier.padding(24.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
        Text("AREA spike", style = MaterialTheme.typography.headlineSmall)
        // Le libellé du champ est lu par TalkBack.
        OutlinedTextField(
            value = address,
            onValueChange = { address = it },
            label = { Text("Adresse du serveur") },
            singleLine = true,
            modifier = Modifier.fillMaxWidth(),
        )
        Button(onClick = {
            status = "Test en cours…"
            scope.launch { status = withContext(Dispatchers.IO) { checkServer(address).message } }
        }) { Text("Tester la connexion") }
        // liveRegion : TalkBack annonce le résultat dès qu'il change.
        Text(status, Modifier.semantics { liveRegion = LiveRegionMode.Polite })
        oauthCode?.let { Text("Code OAuth reçu : $it") }
    }
}
