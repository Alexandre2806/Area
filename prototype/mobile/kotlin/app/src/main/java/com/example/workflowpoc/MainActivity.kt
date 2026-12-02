package com.example.kotlin

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

private val Screen = Color(0xFF0D141D)
private val Card = Color(0xFF1A2530)
private val Muted = Color(0xFF8C9AA8)
private val Green = Color(0xFF45D39A)
private val Red = Color(0xFFFF7777)
private val Blue = Color(0xFF586DF2)
private val Discord = Color(0xFF5865F2)
private val Gmail = Color(0xFFE53935)

data class Workflow(
    val title: String,
    val apps: List<String>,
    val time: String,
    val duration: String,
    val state: State
)

enum class State { ACTIVE, ERROR, PAUSED, NEVER_RUN }

private val workflows = listOf(
    Workflow("Synchronisation GitHub", listOf("Gm", "Dc"), "il y a 2 h", "2,1 s", State.ACTIVE),
    Workflow("Alerte pluie pour demain", listOf("☁", "Dc", "Gm"), "Il y a 2 h", "654 ms", State.ACTIVE),
    Workflow("Rappel du daily", listOf("◷", "Dc", "Gm"), "Il y a 5 h", "522 ms", State.ACTIVE),
    Workflow("Récap des nouvelles PR", listOf("Gh", "Gm"), "Il y a 7 h", "Échec", State.ERROR),
    Workflow("Bug Notion vers issue GitHub", listOf("N", "Gh"), "Hier", "1,5 s", State.ACTIVE),
    Workflow("Réunion annoncée sur Discord", listOf("Dc", "N"), "Il y a 2 j", "800 ms", State.ACTIVE),
    Workflow("Gel prévu, prévenir l'équipe", listOf("☁", "Dc"), "Il y a 9 j", "En pause", State.PAUSED),
    Workflow("Nouvelle issue dans Notion", listOf("Gh", "N"), "Jamais exécuté", "", State.NEVER_RUN),
    Workflow("Notification de déploiement", listOf("Gh", "Dc"), "Il y a 12 j", "1,2 s", State.ACTIVE)
)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            MaterialTheme {
                Surface(
                    modifier = Modifier.fillMaxSize(),
                    color = Screen
                ) {
                    WorkflowScreen()
                }
            }
        }
    }
}

@Composable
private fun WorkflowScreen() {
    var selectedFilter by remember { mutableStateOf("Tous") }
    val visible = when (selectedFilter) {
        "Actifs" -> workflows.filter { it.state == State.ACTIVE }
        "En échec" -> workflows.filter { it.state == State.ERROR }
        else -> workflows
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(Screen)
            .padding(horizontal = 20.dp)
    ) {
        Spacer(Modifier.height(22.dp))

        Spacer(Modifier.height(18.dp))
        Text(
            "Mes workflows",
            color = Color(0xFFF4F6F8),
            fontSize = 23.sp,
            fontWeight = FontWeight.Bold
        )
        Spacer(Modifier.height(3.dp))
        Text("9 workflows · 8 actifs", color = Muted, fontSize = 12.sp)

        Spacer(Modifier.height(17.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            listOf("Tous", "Actifs", "En échec").forEach { filter ->
                FilterChip(
                    label = filter,
                    selected = selectedFilter == filter,
                    onClick = { selectedFilter = filter }
                )
            }
        }

        Spacer(Modifier.height(10.dp))
        LazyColumn(
            modifier = Modifier.weight(1f).fillMaxWidth(),
            verticalArrangement = Arrangement.spacedBy(9.dp),
            contentPadding = PaddingValues(top = 1.dp, bottom = 10.dp)
        ) {
            items(visible) { workflow ->
                WorkflowCard(workflow)
            }
        }
    }
}

@Composable
private fun FilterChip(label: String, selected: Boolean, onClick: () -> Unit) {
    Box(
        modifier = Modifier
            .clip(RoundedCornerShape(9.dp))
            .background(if (selected) Color(0xFF28334E) else Color.Transparent)
            .then(
                if (selected) Modifier else Modifier.border(
                    1.dp, Color(0xFF2C3743), RoundedCornerShape(9.dp)
                )
            )
            .clickable(onClick = onClick)
            .padding(horizontal = 13.dp, vertical = 9.dp)
    ) {
        Text(
            label,
            color = if (selected) Color(0xFF9BAEFF) else Color(0xFFE1E6EB),
            fontSize = 12.sp,
            fontWeight = FontWeight.Medium
        )
    }
}

@Composable
private fun WorkflowCard(workflow: Workflow) {
    val dotColor = when (workflow.state) {
        State.ACTIVE -> Green
        State.ERROR -> Red
        State.PAUSED, State.NEVER_RUN -> Color(0xFF75818D)
    }
    val faded = workflow.state == State.PAUSED

    Row(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(17.dp))
            .background(Card)
            .padding(horizontal = 13.dp, vertical = 13.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Box(
            modifier = Modifier
                .size(12.dp)
                .clip(CircleShape)
                .background(dotColor.copy(alpha = if (faded) 0.8f else 1f))
        )
        Spacer(Modifier.width(11.dp))

        Column(modifier = Modifier.weight(1f)) {
            Text(
                workflow.title,
                color = if (faded) Color(0xFF89939D) else Color(0xFFE8EDF2),
                fontSize = 14.sp,
                fontWeight = FontWeight.SemiBold,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis
            )
            Spacer(Modifier.height(7.dp))
            Row(verticalAlignment = Alignment.CenterVertically) {
                workflow.apps.forEachIndexed { index, app ->
                    if (index > 0) {
                        Text(" → ", color = Muted, fontSize = 11.sp)
                    }
                    AppBadge(app = app)
                }
            }
        }

        Spacer(Modifier.width(8.dp))
        Column(horizontalAlignment = Alignment.End) {
            Text(
                workflow.time,
                color = Color(0xFFE0E6EC),
                fontSize = 11.sp,
                fontWeight = FontWeight.Medium,
                maxLines = 1
            )
            if (workflow.duration.isNotEmpty()) {
                Spacer(Modifier.height(3.dp))
                Text(
                    workflow.duration,
                    color = if (workflow.state == State.ERROR) Red else Muted,
                    fontSize = 10.sp
                )
            }
        }
    }
}

@Composable
private fun AppBadge(app: String) {
    val (bg, fg) = when (app) {
        "Gm" -> Gmail to Color.White
        "Dc" -> Discord to Color.White
        "Gh" -> Color(0xFF202832) to Color(0xFFE5EAF0)
        "N" -> Color(0xFF343A40) to Color(0xFFF0F0F0)
        "☁" -> Color(0xFF159BD7) to Color.White
        else -> Color(0xFFE69A18) to Color.White
    }
    Box(
        modifier = Modifier
            .size(22.dp)
            .clip(RoundedCornerShape(6.dp))
            .background(bg),
        contentAlignment = Alignment.Center
    ) {
        Text(app, color = fg, fontSize = 10.sp, fontWeight = FontWeight.Bold)
    }
}
