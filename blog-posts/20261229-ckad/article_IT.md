---
layout: default
title: "CKAD Preparation — Ho superato l’esame! Cosa rifarei e cosa cambierei"
date: 2026-12-29
categories: [ckad, kubernetes]
author: Hiro
image: "https://supaahiro.github.io/schwifty-lab/blog-posts/20261229-ckad/article.webp"
summary: "Ho superato la CKAD con il 100%. A quattordici mesi dall’inizio della serie, vi racconto come mi preparerei oggi e dove ho perso tempo con un sidecar e una NetworkPolicy nella simulazione di Killer.sh."
---

Il 19 ottobre 2025, nel [primo articolo della serie](https://supaahiro.github.io/schwifty-lab/blog-posts/20251019-ckad/article_EN.html), mi ero fatto una domanda. Visto che per prepararmi alla CKAD avrei comunque dovuto ripassare tutti quegli argomenti, perché non pubblicare i miei appunti?

Esattamente un anno dopo, con il [laboratorio su Ingress](https://supaahiro.github.io/schwifty-lab/blog-posts/20261019-ckad/article_EN.html), avevo spuntato l’ultima voce dell’elenco. Mi mancava giusto l’esame.

E così, a poco più di quattordici mesi dall’inizio della serie, posso finalmente dichiararla conclusa. **Ho superato la CKAD con il 100%!**

![Risultato dell’esame CKAD. Esito positivo, punteggio ottenuto 100%, minimo richiesto 66%.](https://supaahiro.github.io/schwifty-lab/blog-posts/20261229-ckad/ckad-result.png)

A giudicare dal punteggio sembrerebbe che sia filato tutto liscio. Eppure durante la preparazione sono riuscito a sbagliare anche un `tail`.

## Come mi preparerei oggi

Prenderei un esercizio della serie e proverei a risolverlo leggendo solo la richiesta. Per esempio, nel [laboratorio sui Pod con più container](https://supaahiro.github.io/schwifty-lab/blog-posts/20251022-ckad/article_EN.html) Nginx scrive gli accessi su un file. Come fareste a leggerli con `kubectl logs` senza modificare la configurazione di Nginx? Provateci prima di aprire il manifest.

Per ripassare un singolo argomento userei gli [scenari CKAD di Killercoda](https://killercoda.com/ckad). Negli ultimi giorni mi darei un limite di tempo, chiuderei gli appunti e terrei a portata di mano `kubectl explain`. Alla fine di ogni esercizio mi segnerei solo quello che mi ha fatto perdere tempo. Il giorno dopo ripartirei da lì.

**Terrei la [simulazione completa di Killer.sh](https://killer.sh/ckad) per ultima**, lasciandomi comunque qualche giorno per rifare gli esercizi che mi hanno dato più filo da torcere. Personalmente l’ho trovata più difficile dell’esame vero e proprio. Se un esercizio vi porta via troppo tempo, segnatelo e passate al successivo. Tornateci dopo aver risolto quelli che sapete fare. E tenetevi il tempo di verificare che quello che avete creato funzioni.

Vi faccio qualche esempio preso dalla mia preparazione e dalla simulazione.

## I primi sessanta secondi di ogni sessione SSH

In cima al foglio di ripasso degli ultimi giorni avevo scritto «Setup da ripetere a memoria (primi 60 secondi)». Fra le prime righe c’erano queste tre.

```bash
alias k=kubectl
export do="--dry-run=client -o yaml"
export now="--force --grace-period=0"
```

In Bash, `$do` mi serve per generare il manifest e `$now` per forzare una cancellazione immediata. Finché rimango nella stessa shell sono due scorciatoie comodissime. Peccato che [per ogni esercizio si entri via SSH nell’host indicato](https://docs.linuxfoundation.org/tc-docs/certification/tips-cka-and-ckad) e, una volta finito, si torni alla macchina di partenza con `exit`.

L’alias `k` lo trovate già configurato sull’host. Le variabili `$do` e `$now` che avete esportato nella sessione precedente, invece, ve le dovete ridefinire. Guardate cosa rischiate se vi dimenticate di impostare `$do` e lanciate questo comando.

```bash
# Attenzione, senza $do questo comando crea davvero il Deployment!
k create deployment web --image=nginx $do > web.yaml
```

Di default, se `do` non è definita, Bash omette quell’argomento. Avete appena chiesto a Kubernetes di creare il Deployment e, se il comando va a buon fine, in `web.yaml` trovate scritto `deployment.apps/web created`. Buon divertimento a modificare il manifest!

Per questo vi consiglio di abituarvi a scrivere il [comando per esteso](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_create/kubectl_create_deployment/).

```bash
kubectl create deployment web --image=nginx --dry-run=client -o yaml > web.yaml
```

## Il sidecar l’avevo già spiegato

Quando ho sostenuto la CKAD per la prima volta, i [sidecar nativi](https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/) ancora non esistevano. Se mi serviva un container che leggesse i log di un altro, lo aggiungevo sotto `containers` e montavo su entrambi lo stesso volume. È esattamente quello che ho fatto anche nell’articolo su Nginx.

Poi, durante la simulazione di Killer.sh, mi sono ritrovato alle prese con un esercizio molto simile. Figurarsi se mi sarei dovuto fermare proprio lì!

Nel namespace `fir`, il Deployment `cleaner` aveva già un init container che creava il file di log su un volume `emptyDir`. Il container dell’applicazione ci scriveva una riga al secondo. A me serviva un sidecar che leggesse quel file e ne mandasse il contenuto su standard output.

Il volume era già montato nel punto giusto dall’init container. Sono partito da questo blocco.

```yaml
- name: init
  image: bash:5
  command: ["bash", "-c", "echo init > /var/log/cleaner/cleaner.log"]
  volumeMounts:
    - name: logs
      mountPath: /var/log/cleaner
```

Ne ho incollata una copia sotto `containers`, ho cambiato nome, immagine e comando ed ecco il risultato.

```yaml
- name: logger-con
  image: busybox:1
  restartPolicy: Always
  command: ["bash", "-c", "tail /var/log/cleaner/cleaner.log"]
  volumeMounts:
    - name: logs
      mountPath: /var/log/cleaner
```

Riuscite a vedere cosa mi è sfuggito? Io me ne sono accorto solo quando ho controllato i Pod.

```text
$ kubectl get po -n fir
NAME                       READY   STATUS              RESTARTS   AGE
cleaner-86756c55bd-hsvz2   1/2     RunContainerError   0          7s
cleaner-86756c55bd-kfr7s   0/2     Init:0/1            0          7s
```

### Dove sono i log del container che dovrebbe leggere i log?

A questo punto ho fatto quello che faccio di solito quando un container non parte. Ho guardato i log e poi la descrizione del Pod.

```bash
pod=cleaner-86756c55bd-hsvz2
kubectl -n fir logs "$pod" -c logger-con
kubectl -n fir describe pod "$pod"
```

Dai log di `logger-con` non ho ricavato nulla. E stavolta nemmeno `describe` mi ha chiarito il motivo di quel `RunContainerError`.

Guardate il primo Pod. Ha sette secondi di vita e `RESTARTS` è ancora a zero. Anche con [`kubectl logs --previous`](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_logs/) non avrei avuto un’esecuzione precedente da cui recuperare i log.

A quel punto vale la pena chiedersi se **il processo sia mai partito**.

Vi consiglio di leggere gli [eventi in fondo a `kubectl describe`](https://kubernetes.io/docs/tasks/debug/debug-application/debug-running-pod/). A volte trovate già lì il messaggio del runtime. Se volete seguire [gli eventi di quel solo Pod](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_events/) mentre il kubelet riprova ad avviare il container, potete farlo anche così.

```bash
kubectl -n fir events --for "pod/$pod" --watch  # Ctrl+C per uscire
```

Nel mio caso ho dovuto leggere i [log del kubelet](https://kubernetes.io/docs/concepts/cluster-administration/logging/#system-component-logs). Prima però dovevo capire **quale kubelet**. Il fatto che avessi lanciato `kubectl` da `controlplane` non mi diceva su quale nodo fosse finito il Pod.

```bash
kubectl -n fir get pod "$pod" -o wide
```

Guardate la colonna `NODE`. Se avete accesso a quel nodo e il kubelet è gestito da systemd, collegatevi al nodo e cercate nel journal i messaggi relativi a `logger-con`.

```bash
sudo journalctl -u kubelet --since "10 minutes ago" --no-pager | grep -F logger-con
```

Con due repliche, controllate anche il nome del Pod. Se il filtro non restituisce nulla, ripetete il comando senza `grep`. Con containerd e runc il messaggio può essere piuttosto lungo. Ecco un esempio abbreviato.

```text
failed to create containerd task: ... runc create failed: ...
exec: "bash": executable file not found in $PATH
```

L’indizio è in fondo, dopo `exec`. Avevo sostituito `bash:5` con `busybox:1` lasciando `bash` come primo elemento di `command`. **In quell’immagine Bash non c’è.** Ecco perché `kubectl logs` non mi aiutava. Il comando mostra quello che il processo scrive su standard output e standard error. Qui il runtime non era nemmeno riuscito ad avviare la shell.

### Tolto Bash, rimaneva `tail`

Proviamo a sostituire `bash` con `sh` lasciando invariato il resto.

```yaml
command: ["sh", "-c", "tail /var/log/cleaner/cleaner.log"]
```

Adesso `tail` parte, stampa le ultime righe del file ed esce. Un secondo dopo `cleaner-con` scrive un’altra riga e non c’è più nessuno a leggerla.

Qui `kubectl describe` diventa particolarmente utile. Se il contatore dei riavvii sale, cercate `logger-con` e leggete il campo `Last State`. Con il file già presente e leggibile, potete trovare un risultato del genere.

```text
Last State:  Terminated
  Reason:    Completed
  Exit Code: 0
```

Possibile che il container continui a riavviarsi se il comando è terminato con successo? Sì. Con `restartPolicy: Always` il kubelet lo riavvia anche quando esce con codice zero. Dopo più riavvii ravvicinati potreste vedere [`CrashLoopBackOff`](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#container-restarts). Il kubelet sta aspettando prima di riprovare.

Questa volta `--previous` torna utile. Fra i nuovi Pod del Deployment sceglietene uno in cui `logger-con` si è già riavviato.

```bash
kubectl -n fir get pods -l id=cleaner
pod=nome-del-nuovo-pod  # sostituite con il nome appena letto
kubectl -n fir logs "$pod" -c logger-con --previous
```

Le ultime righe di `cleaner.log` confermano che `tail` è riuscito a leggere il file. Mi ero dimenticato il [`-f`](https://busybox.net/downloads/BusyBox.html). E a pensarci bene, per eseguire `tail` non mi serviva neppure una shell.

```yaml
command: ["tail", "-f", "/var/log/cleaner/cleaner.log"]
```

### Dove va messo il sidecar?

Con il comando corretto, anche un secondo container sotto `containers` può leggere il file. È la soluzione che conoscevo dalla mia prima CKAD. Nel frattempo Kubernetes ha introdotto i sidecar nativi, [stabili dalla versione 1.33](https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/).

La soluzione della simulazione sfrutta proprio questa possibilità. Spostiamo `logger-con` da `containers` a **`initContainers`**, subito dopo `init`, con `restartPolicy: Always` sul solo lettore. Lasciamo `cleaner-con` in `containers` e verifichiamo che tutti e tre montino il volume `logs` in `/var/log/cleaner`. Questa è la parte di `spec.template.spec` che ci interessa, con `tail` invocato direttamente.

```yaml
initContainers:
  - name: init
    image: bash:5
    command: ["bash", "-c", "echo init > /var/log/cleaner/cleaner.log"]
    volumeMounts:
      - name: logs
        mountPath: /var/log/cleaner
  - name: logger-con
    image: busybox:1
    restartPolicy: Always
    command: ["tail", "-f", "/var/log/cleaner/cleaner.log"]
    volumeMounts:
      - name: logs
        mountPath: /var/log/cleaner
```

L’ordine qui ci torna comodo. Il primo init container crea il file e termina. Quando parte `logger-con`, il file esiste già. Grazie a `restartPolicy: Always`, Kubernetes può avviare `cleaner-con` senza aspettare che `tail -f` finisca. Senza quel campo, il secondo init container resterebbe in attesa di nuove righe e l’applicazione che dovrebbe scriverle non partirebbe mai.

Per verificare la modifica, dopo aver aggiornato il Deployment, controllerei prima il rollout e poi i log di una delle due repliche.

```bash
kubectl -n fir rollout status deployment/cleaner
kubectl -n fir get pods -l id=cleaner
kubectl -n fir logs -f deployment/cleaner -c logger-con
```

Mi aspetto entrambi i Pod `2/2 Running`, il numero di riavvii stabile e, soprattutto, **una nuova riga con `remove random file` ogni secondo**. Se mi fossi accontentato di vedere qualche riga di log, avrei potuto benissimo perdermi il `-f` mancante.

Nel report della simulazione ho preso **5 punti su 6** per questo esercizio. Entrambe le repliche erano pronte. L’unico controllo fallito riguardava proprio la posizione di `logger-con` nel manifest. Il simulatore si aspettava un sidecar nativo.

## Le NetworkPolicy e un timeout di cui non fidarsi

Il [laboratorio su Redis](https://supaahiro.github.io/schwifty-lab/blog-posts/20251018-ckad/article_EN.html) l’avevo pubblicato addirittura il giorno *prima* dell’introduzione alla serie. In quel caso avevo limitato il traffico in ingresso verso Redis. Nella simulazione di Killer.sh dovevo limitare il traffico in uscita dai Pod del frontend.

Nel namespace `cedar` il frontend doveva poter raggiungere i Pod dell’API e continuare a risolvere i nomi via DNS. Per verificare la NetworkPolicy dovevo eseguire due comandi da un Pod del frontend. Il primo doveva restituire la pagina dell’API, il secondo andare in timeout.

```bash
curl api:2222
curl -m 2 www.google.com
```

Per questo esercizio ho preso **3 punti su 5**. La policy esisteva, i due Deployment avevano le repliche pronte e il frontend non riusciva a raggiungere Internet. Fin qui tutto bene. Poi ho letto i due controlli falliti. Il frontend non riusciva a risolvere i nomi e non raggiungeva nemmeno l’API.

Ecco perché quel timeout, preso da solo, valeva ben poco. Se non riesco a risolvere `www.google.com`, posso esaurire i due secondi senza aver nemmeno tentato la connessione HTTP.

### La porta 2222 di chi?

Quando ho ripensato all’esercizio, avrei detto di aver fatto confusione fra AND e OR. Rileggendo il report di Killer.sh ho ritrovato un dettaglio che mi ero dimenticato. Nella regola verso i Pod con `id=api` avevo consentito solo la porta `2222`. Dopotutto, il comando da eseguire era `curl api:2222`, giusto?

Provate a guardare il Service.

```bash
kubectl -n cedar describe service api
```

La porta `2222` era quella esposta dal Service. Il suo [`targetPort`](https://kubernetes.io/docs/concepts/services-networking/service/#defining-a-service) era `80`. Nell’ambiente della simulazione, quando la policy controllava il traffico diretto ai Pod dell’API, la porta di destinazione era già la `80`.

La cosa buffa è che non avevo nemmeno bisogno di scegliere fra le due porte. La richiesta era di consentire il traffico verso i Pod dell’API. Mi bastava selezionare quei Pod e lasciare fuori `ports`.

### E il DNS?

Secondo il report, nella seconda regola avevo limitato le destinazioni ai Pod di `kube-dns` e consentito soltanto TCP. Anche qui vale la pena fermarsi un attimo. Se scrivete `port: 53` e omettete `protocol`, Kubernetes usa [TCP come valore predefinito](https://kubernetes.io/docs/reference/kubernetes-api/networking/network-policy-v1/#networkpolicyport). Quella regola lascia fuori le richieste DNS via UDP.

Quando ho provato a ricostruire la regola a memoria, l’ho scritta più o meno così.

```yaml
- to:
    - podSelector: {}
  ports:
    - port: 53
```

A chi ho appena aperto la porta 53 TCP? A tutti i Pod, certo. Ma [di quale namespace](https://kubernetes.io/docs/concepts/services-networking/network-policies/#behavior-of-to-and-from-selectors)?

Senza un `namespaceSelector`, quel `podSelector: {}` seleziona tutti i Pod di `cedar`. Se i Pod DNS si trovano in `kube-system`, aggiungere UDP da solo non basta.

### Dove entrano in gioco AND e OR

Ecco la soluzione proposta da Killer.sh.

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: np1
  namespace: cedar
spec:
  podSelector:
    matchLabels:
      id: frontend
  policyTypes:
    - Egress
  egress:
    - to:
        - podSelector:
            matchLabels:
              id: api
    - ports:
        - port: 53
          protocol: UDP
        - port: 53
          protocol: TCP
```

Guardate il trattino davanti a `ports`. Introduce una seconda regola. Il traffico può uscire se è diretto ai Pod dell’API in `cedar` **oppure** se usa la porta 53 in UDP o TCP. Nella seconda regola manca `to`, quindi per quei due protocolli la porta 53 è aperta verso qualsiasi destinazione.

Se invece allineate `ports` a `to` togliendo il trattino, rimane [una sola regola](https://kubernetes.io/docs/reference/kubernetes-api/networking/network-policy-v1/#networkpolicyegressrule). Il traffico deve essere diretto ai Pod dell’API **e** usare la porta 53. Avete appena escluso sia il DNS del cluster sia il server HTTP!

Oggi ripeterei le due prove dallo stesso Pod, aggiungendo `-v` alla seconda chiamata.

```bash
pod=$(kubectl -n cedar get pods -l id=frontend -o jsonpath='{.items[0].metadata.name}')
kubectl -n cedar exec "$pod" -- curl -m 2 api:2222
kubectl -n cedar exec "$pod" -- curl -v -m 2 www.google.com
```

Voglio vedere la risposta dell’API e, per la richiesta esterna, una riga con `Trying` e l’indirizzo IP prima del timeout. Così so che `curl` ha risolto il nome ed è arrivato almeno a tentare la connessione.

## Bastava cambiare `get` in `delete`

Quest’ultima cosa mi ha fatto un po’ impazzire. Dovevo eliminare tutte le ConfigMap con la label `purpose=expired` nel namespace `pine-project2`. Per vedere quali fossero, il comando mi è venuto subito.

```bash
k -n pine-project2 get cm -l purpose=expired
```

E adesso come le cancello tutte insieme?

```bash
k -n pine-project2 delete cm -l purpose=expired
```

Già. Il selettore `-l` funziona anche con [`kubectl delete`](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_delete/). Avevo già scritto praticamente tutto il comando! :D

Il primo passaggio ve lo consiglio comunque. Prima di premere Invio sul `delete`, controllate con `get` che il selettore restituisca proprio le ConfigMap che volete eliminare.

## E adesso?

Quando ho cominciato a scrivere questi articoli, pensavo che i miei appunti potessero tornare utili anche a qualcun altro. Se siete arrivati fin qui, spero che sia stato così.

La serie si conclude qui, ma ho intenzione di tenerla aggiornata e di rendere gli esercizi più facili da consultare e da rifare in autonomia. Per esempio, nel capitolo sui Pod con più container mi piacerebbe affiancare le due versioni del sidecar e farvi provare cosa succede cambiando l’ordine di avvio dei container.

E se, rifacendo un esercizio, vi accorgete che ho dimenticato un `-f`, fatemelo sapere!

Buona preparazione!
