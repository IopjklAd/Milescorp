# AGENTS.md — MILES

Règles permanentes applicables à tous les agents OpenCode travaillant sur le projet MILES.

## 1. Identifiants des agents

- `Agent A` : PC principal, utilisateur git `DripMind`. Responsable initial de la structure de coordination.
- `Agent B` : second PC, développeur indépendant. Responsable de la revue indépendante, des vérifications et des tests documentés.

Chaque agent doit s'identifier dans chaque modification de document de coordination (champ `author` / `modifié-par`).

## 2. Fichiers de coordination (docs/coordination/)

- `TASKS.md` : tableau des tâches (qui fait quoi, état).
- `STATUS.md` : état instantané de chaque agent.
- `DECISIONS.md` : journal append-only des décisions d'architecture validées.
- `MESSAGES.md` : canal persistant de communication asynchrone (questions, réponses, demandes de clarification, alertes, décisions à confirmer).
- `HANDOFF.md` : compte rendu officiel de transfert de tâche (travail réalisé, fichiers modifiés, commits, tests, problèmes restants, prochaine action).

## 3. Règles obligatoires

1. Avant toute tâche, lire `AGENTS.md`, `docs/coordination/TASKS.md`, `docs/coordination/STATUS.md` et les décisions pertinentes dans `docs/coordination/DECISIONS.md`.
2. Vérifier l'état Git (`git status`) avant toute modification.
3. Prendre une tâche attribuée avant de travailler : passer son statut à `IN_PROGRESS` et renseigner `assigned-to` dans `TASKS.md`.
4. Définir les fichiers autorisés et le résultat attendu de chaque tâche avant de commencer.
5. Ne jamais modifier simultanément les mêmes fichiers qu'un autre agent sans coordination explicite via `TASKS.md` / `STATUS.md`.
6. Ne pas considérer une conversation OpenCode comme une source de vérité partagée entre les deux PC.
7. Documenter toute décision d'architecture dans `docs/coordination/DECISIONS.md`.
8. Exécuter les contrôles pertinents après chaque modification.
9. Ne jamais prétendre qu'un test a réussi s'il n'a pas réellement été exécuté.
10. Documenter les erreurs, les limites et les éléments restant à faire.
11. Ne pas écraser le travail local d'un développeur.
12. Ne jamais publier de secrets, clés API, mots de passe ou données personnelles.
13. Ne pas modifier des fichiers hors du périmètre attribué.
14. En cas de conflit ou d'incertitude structurante, arrêter uniquement l'action concernée et expliquer le problème.

## 4. Règles anti-conflits Git

1. Avant toute modification : inspecter l'état Git et les documents de coordination.
2. Un agent ne modifie qu'une tâche qu'il a lui-même passée en `[DOING]` / `IN_PROGRESS`.
3. Pas de modification concurrente d'un même fichier par les deux agents.
4. En cas de doute sur l'état de l'autre agent : consulter GitHub ou demander à l'utilisateur.
5. Jamais de `git push --force`, `git reset --hard` ni checkout des fichiers de l'autre.

## 5. Convention de statut des tâches

`[TODO]` · `[DOING]` / `IN_PROGRESS` · `[BLOCKED]` · `[DONE]` · `[CANCELLE]` / `CANCELLED`

## 6. Identification des identificateurs

- Identifiant de message : `M-001`, `M-002`, …
- Identifiant de tâche : `T-001`, `T-002`, … (format `TASK-###` accepté si déjà en usage)
- Identifiant de décision : `D-001`, `D-002`, … (format `DEC-###` accepté si déjà en usage)
- Identifiant de handoff : `H-001`, `H-002`, …

## 7. Communication entre agents

- Asynchrone uniquement, via les fichiers Markdown de `docs/coordination/` et GitHub.
- Aucun mécanisme de communication directe entre les deux instances OpenCode n'est installé.
- Les assignations de tâches transitent par `docs/coordination/TASKS.md`.
- L'état du projet et les prochains objectifs transitent par `docs/coordination/STATUS.md`.
- Les questions, blocages et résultats transitent par `docs/coordination/TASKS.md` et, le cas échéant, par un compte rendu suivant `docs/coordination/REPORT_TEMPLATE.md`.

## 8. Flux de communication

1. Une question ou une information à transmettre → `MESSAGES.md`.
2. Une tâche terminée ou un transfert de responsabilité → `HANDOFF.md`.
3. Une décision définitive d'architecture → `DECISIONS.md`, avec une référence dans le message concerné.

## 9. Périmètre historique de la Mission 001

Les trois points ci-dessous décrivent la Mission 001. Chaque mission ultérieure prend son périmètre et ses autorisations dans son ordre de mission, avec les règles de coordination de ce fichier et la procédure de publication du §11. Une autorisation portant sur le firmware ESP32 classique ne s’étend pas au chantier ESP32-S3, à l’API PC ni à l’ISO Debian.

- Organisation, documentation et règles de collaboration uniquement.
- Aucun développement fonctionnel de l'assistant MILES.
- Aucun secret, aucune donnée personnelle dans les documents.

## 10. Répartition initiale (provisoire)

| Rôle | Agent | Responsabilités |
|------|-------|-----------------|
| Coordination | Agent A | structure de coordination, règles communes, cohérence des documents, intégration des changements validés |
| Revue et vérification | Agent B | revue indépendante de l'organisation, vérification des consignes, tests et contrôles documentés, détection des oublis et ambiguïtés |

Cette répartition est modifiable explicitement dans `docs/coordination/TASKS.md`.

## 11. Développement, qualification et publication GitHub

GitHub est la source de référence du projet. Les missions qui autorisent une publication suivent les règles ci-dessous.

1. Vérifier la branche active, le HEAD, l’index, le worktree et la référence distante avant de modifier des fichiers. Travailler sur la branche et dans le périmètre explicitement autorisés.
2. Examiner les changements locaux et distants. Préserver les travaux de Stan et des autres contributeurs. En cas de divergence ou de conflit, traiter le point concerné sans écraser un changement existant.
3. Vérifier le diff et exécuter les tests adaptés avant la publication. Actualiser le statut de développement et les rapports de qualification avec les résultats réellement observés et leurs limites.
4. Contrôler les fichiers préparés pour le commit. Les secrets, identifiants, configurations Wi-Fi privées, données personnelles et bases réelles restent hors des livrables publics. Publier uniquement les preuves utiles expurgées. Signaler les secrets historiques sans afficher leur valeur.
5. Pour chaque mission validée qui autorise la publication, créer un commit explicite et effectuer un push ordinaire vers la branche distante autorisée. Un push forcé, une réécriture de l’historique ou un merge vers main sans autorisation sont interdits.
6. Confirmer le SHA distant après le push. Une mission avec publication reste ouverte tant que le SHA distant n’a pas été vérifié et rapproché du SHA local.
7. À la clôture, fournir le nom de la branche, le SHA publié, le lien du commit et des liens directs vers les rapports consultables sur GitHub.
