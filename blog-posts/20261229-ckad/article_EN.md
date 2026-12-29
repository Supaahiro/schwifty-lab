---
layout: default
title: "CKAD Preparation — I Passed! What I’d Do Again and What I’d Change"
date: 2026-12-29
categories: [ckad, kubernetes]
author: Hiro
image: "https://supaahiro.github.io/schwifty-lab/blog-posts/20261229-ckad/article.webp"
summary: "I passed the CKAD exam with a score of 100%. Fourteen months after starting this series, I share how I’d prepare today and how a sidecar and a NetworkPolicy tripped me up in the Killer.sh simulator."
---

On October 19, 2025, in the [first post of this series](https://supaahiro.github.io/schwifty-lab/blog-posts/20251019-ckad/article_EN.html), I asked myself a question. If I was going to review all these topics for the CKAD exam anyway, why not publish my notes?

Exactly a year later, I checked the last item off the list with the [Ingress lab](https://supaahiro.github.io/schwifty-lab/blog-posts/20261019-ckad/article_EN.html). All I had left to do was take the exam.

So, a little over fourteen months after I started this series, I can finally wrap it up. **I passed the CKAD exam with a score of 100%!**

![CKAD exam results. I passed with a score of 100%. The passing score was 66%.](https://supaahiro.github.io/schwifty-lab/blog-posts/20261229-ckad/ckad-result.png)

Looking at that score, you’d think everything went smoothly. At one point during practice, I even managed to get `tail` wrong.

## How I’d Prepare Today

I’d pick an exercise from the series, read just the task description and try to solve it. Take the [multi-container Pod lab](https://supaahiro.github.io/schwifty-lab/blog-posts/20251022-ckad/article_EN.html), for instance. Nginx writes its access log to a file. How would you read it with `kubectl logs` without changing the Nginx configuration? Give it a try before you open the manifest.

To brush up on a particular topic, I’d use [Killercoda’s CKAD scenarios](https://killercoda.com/ckad). In the last few days before the exam, I’d set a timer, put my notes away and keep `kubectl explain` handy. After each exercise, I’d jot down just the things that slowed me down. That’s where I’d pick up the next day.

**I’d save the [full Killer.sh simulation](https://killer.sh/ckad) for last**, leaving myself a few days to redo the exercises that gave me the most trouble. Personally, I found the simulation harder than the actual exam. If you’re spending too long on a task, flag it and move on. Come back to it once you’ve finished the ones you know how to do. And leave yourself enough time to check that what you’ve built actually works.

Let me give you a few examples from my practice sessions and the simulation.

## The First 60 Seconds of Every SSH Session

My cheat sheet for the last few days before the exam started with the heading “Setup from memory (first 60 seconds).” Underneath it, I had these three lines.

```bash
alias k=kubectl
export do="--dry-run=client -o yaml"
export now="--force --grace-period=0"
```

In Bash, I use `$do` to generate a manifest and `$now` to force an immediate deletion. Both shortcuts are incredibly handy as long as I stay in the same shell. There’s just one catch. [For each task, you SSH into the designated host](https://docs.linuxfoundation.org/tc-docs/certification/tips-cka-and-ckad). When you’re done, you type `exit` to get back to the machine you started from.

The `k` alias is already set up on the host. You’ll have to define `$do` and `$now` all over again, though. Imagine you forget to set `$do` and run this command.

```bash
# Careful! Without $do, this actually creates the Deployment!
k create deployment web --image=nginx $do > web.yaml
```

By default, if `do` is unset, Bash drops that argument. You’ve just asked Kubernetes to create the Deployment. If the command succeeds, all you’ll find in `web.yaml` is `deployment.apps/web created`. Have fun editing that manifest!

That’s why I’d get into the habit of typing out the [full command](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_create/kubectl_create_deployment/).

```bash
kubectl create deployment web --image=nginx --dry-run=client -o yaml > web.yaml
```

## I’d Already Written About Sidecars!

The first time I took the CKAD exam, [native sidecars](https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/) didn’t exist yet. If I needed one container to read another container’s logs, I’d add it under `containers` and mount the same volume in both. That’s exactly what I did in the Nginx post, too.

Then I came across a very similar exercise in the Killer.sh simulator. Surely *this* wasn’t going to be the one I got stuck on!

In the `fir` namespace, the `cleaner` Deployment already had an init container that created a log file on an `emptyDir` volume. The application container wrote a line to it every second. I needed a sidecar to read the file and send its contents to standard output.

The init container already had the volume mounted in the right place, so I started with this block.

```yaml
- name: init
  image: bash:5
  command: ["bash", "-c", "echo init > /var/log/cleaner/cleaner.log"]
  volumeMounts:
    - name: logs
      mountPath: /var/log/cleaner
```

I pasted a copy under `containers`, changed the name, image and command, and ended up with this.

```yaml
- name: logger-con
  image: busybox:1
  restartPolicy: Always
  command: ["bash", "-c", "tail /var/log/cleaner/cleaner.log"]
  volumeMounts:
    - name: logs
      mountPath: /var/log/cleaner
```

Can you spot what I missed? I didn’t notice anything was wrong until I checked the Pods.

```text
$ kubectl get po -n fir
NAME                       READY   STATUS              RESTARTS   AGE
cleaner-86756c55bd-hsvz2   1/2     RunContainerError   0          7s
cleaner-86756c55bd-kfr7s   0/2     Init:0/1            0          7s
```

### Where Are the Logs for the Container That’s Supposed to Read the Logs?

I did what I usually do when a container won’t start. I checked the logs and then ran `kubectl describe` on the Pod.

```bash
pod=cleaner-86756c55bd-hsvz2
kubectl -n fir logs "$pod" -c logger-con
kubectl -n fir describe pod "$pod"
```

The logs for `logger-con` gave me nothing to go on. And this time, even `describe` didn’t tell me what was behind that `RunContainerError`.

Take a look at the first Pod. It’s seven seconds old and `RESTARTS` is still at zero. Even with [`kubectl logs --previous`](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_logs/), there was no previous instance to get logs from.

At that point, it’s worth asking yourself one question. **Did the process ever start?**

I’d start by reading the [events at the bottom of the `kubectl describe` output](https://kubernetes.io/docs/tasks/debug/debug-application/debug-running-pod/). Sometimes the runtime error message is right there. You can also [watch the events for just that Pod](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_events/) as the kubelet tries to start the container again.

```bash
kubectl -n fir events --for "pod/$pod" --watch  # Ctrl+C to stop
```

In my case, I had to dig into the [kubelet logs](https://kubernetes.io/docs/concepts/cluster-administration/logging/#system-component-logs). First, though, I had to figure out **which kubelet**. Running `kubectl` from `controlplane` told me nothing about which node the Pod had landed on.

```bash
kubectl -n fir get pod "$pod" -o wide
```

Check the `NODE` column. If you have access to that node and systemd manages the kubelet, log in to the node and search the journal for messages about `logger-con`.

```bash
sudo journalctl -u kubelet --since "10 minutes ago" --no-pager | grep -F logger-con
```

With two replicas, make sure you check the Pod name, too. If the filter turns up nothing, try again without `grep`. With containerd and runc, the message can get pretty long. Here’s an abbreviated example.

```text
failed to create containerd task: ... runc create failed: ...
exec: "bash": executable file not found in $PATH
```

The clue is right at the end, after `exec`. I’d switched from `bash:5` to `busybox:1` and left `bash` as the first item in `command`. **That image doesn’t have Bash.** Now it made sense that `kubectl logs` hadn’t helped. It shows you what the process writes to standard output and standard error. The runtime hadn’t even managed to start the shell.

### And Then There Was `tail`

Let’s replace `bash` with `sh` and leave everything else as it is.

```yaml
command: ["sh", "-c", "tail /var/log/cleaner/cleaner.log"]
```

Now `tail` starts, prints the last few lines of the file and exits. A second later, `cleaner-con` writes another line and there’s nobody left to read it.

This is where `kubectl describe` comes in handy. If the restart count keeps climbing, look for `logger-con` and check `Last State`. If the file exists and the container can read it, you might see something like this.

```text
Last State:  Terminated
  Reason:    Completed
  Exit Code: 0
```

Wait a minute. Can a container keep restarting even if the command succeeded? Yes. With `restartPolicy: Always`, the kubelet restarts the container even when it exits with code zero. After several restarts in quick succession, you may see [`CrashLoopBackOff`](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#container-restarts). The kubelet is waiting a bit before trying again.

This time, `--previous` comes in handy. Pick one of the Deployment’s new Pods where `logger-con` has already restarted.

```bash
kubectl -n fir get pods -l id=cleaner
pod=new-pod-name  # replace with the Pod name you just looked up
kubectl -n fir logs "$pod" -c logger-con --previous
```

The last few lines of `cleaner.log` confirm that `tail` could read the file just fine. I’d forgotten the [`-f`](https://busybox.net/downloads/BusyBox.html). And come to think of it, I didn’t even need a shell to run `tail`.

```yaml
command: ["tail", "-f", "/var/log/cleaner/cleaner.log"]
```

### Where Does the Sidecar Go?

With the command fixed, a second container under `containers` can read the file. That’s the approach I knew from my first CKAD exam. Kubernetes has since introduced native sidecars, which [became stable in v1.33](https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/).

That’s what the simulator’s solution uses. Let’s move `logger-con` from `containers` to **`initContainers`**, right after `init`, and set `restartPolicy: Always` on the log reader alone. We’ll leave `cleaner-con` under `containers` and make sure all three containers mount the `logs` volume at `/var/log/cleaner`. Here’s the relevant part of `spec.template.spec`, with `tail` running directly.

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

The startup order works in our favor here. The first init container creates the file and exits. By the time `logger-con` starts, the file is already there. Thanks to `restartPolicy: Always`, Kubernetes can start `cleaner-con` without waiting for `tail -f` to finish. Leave that field out and the second init container will sit there waiting for new lines from an application that never gets to start.

After updating the Deployment, I’d check the rollout and then follow the logs from one of the two replicas.

```bash
kubectl -n fir rollout status deployment/cleaner
kubectl -n fir get pods -l id=cleaner
kubectl -n fir logs -f deployment/cleaner -c logger-con
```

I’d expect to see both Pods at `2/2 Running`, a steady restart count and, most importantly, **a new line containing `remove random file` every second**. If I’d stopped checking after the first few lines, I might never have noticed I’d left out the `-f`.

I scored **5 out of 6** on this exercise in the simulator. Both replicas were ready. The only check I failed was the one about where I’d put `logger-con` in the manifest. The simulator expected a native sidecar.

## NetworkPolicies and a Timeout I Wouldn’t Trust

The [Redis lab](https://supaahiro.github.io/schwifty-lab/blog-posts/20251018-ckad/article_EN.html) actually went live the day *before* the introduction to this series. In that lab, I restricted incoming traffic to Redis. In the Killer.sh simulation, I had to restrict outgoing traffic from the frontend Pods.

In the `cedar` namespace, the frontend needed to be able to reach the API Pods and still resolve names via DNS. To test the NetworkPolicy, I had to run two commands from a frontend Pod. The first was supposed to return the page served by the API. The second was supposed to time out.

```bash
curl api:2222
curl -m 2 www.google.com
```

I scored **3 out of 5** on this one. The policy existed, both Deployments had their replicas ready and the frontend couldn’t reach the internet. So far, so good. Then I read the two checks I’d failed. The frontend couldn’t resolve names and it couldn’t reach the API either.

That’s why the timeout on its own told me very little. If I can’t resolve `www.google.com`, I can use up those two seconds without ever trying to establish an HTTP connection.

### Whose Port Is 2222, Anyway?

When I thought back to this exercise, I figured I’d mixed up AND and OR. Then I reread the Killer.sh report and spotted a detail I’d forgotten. In the rule for traffic going to Pods labeled `id=api`, I’d allowed only port `2222`. After all, the command I was supposed to run was `curl api:2222`, right?

Take a look at the Service.

```bash
kubectl -n cedar describe service api
```

The Service exposed port `2222`. Its [`targetPort`](https://kubernetes.io/docs/concepts/services-networking/service/#defining-a-service) was `80`. In the simulator’s environment, by the time the policy checked the traffic heading to the API Pods, the destination port was already `80`.

The funny thing is, I didn’t even have to choose between the two ports. The task was to allow traffic to the API Pods. All I had to do was select those Pods and leave out `ports`.

### What About DNS?

According to the report, I’d restricted the second rule to the `kube-dns` Pods and allowed only TCP. Here’s a detail worth pausing over. If you specify `port: 53` and leave out `protocol`, Kubernetes [defaults to TCP](https://kubernetes.io/docs/reference/kubernetes-api/networking/network-policy-v1/#networkpolicyport). That leaves DNS queries over UDP out of the picture.

When I tried to recreate the rule from memory, I came up with something like this.

```yaml
- to:
    - podSelector: {}
  ports:
    - port: 53
```

So which Pods have I just allowed the frontend to reach on TCP port 53? All of them, of course. But [in which namespace](https://kubernetes.io/docs/concepts/services-networking/network-policies/#behavior-of-to-and-from-selectors)?

Without a `namespaceSelector`, that `podSelector: {}` selects all the Pods in `cedar`. If the DNS Pods are in `kube-system`, adding UDP alone won’t do the trick.

### Where AND and OR Come In

Here’s the solution Killer.sh suggests.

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

See the dash in front of `ports`? It starts a second rule. Traffic can leave the frontend Pods if it’s headed for the API Pods in `cedar` **or** if it uses port 53 over UDP or TCP. The second rule has no `to` field, so it allows traffic to any destination on port 53 over either protocol.

Now take the dash away and line up `ports` with `to`. You’re left with [a single rule](https://kubernetes.io/docs/reference/kubernetes-api/networking/network-policy-v1/#networkpolicyegressrule). Traffic has to be headed for the API Pods **and** use port 53. You’ve just ruled out both the cluster DNS server and the HTTP server!

Today I’d run both tests from the same Pod and add `-v` to the second call.

```bash
pod=$(kubectl -n cedar get pods -l id=frontend -o jsonpath='{.items[0].metadata.name}')
kubectl -n cedar exec "$pod" -- curl -m 2 api:2222
kubectl -n cedar exec "$pod" -- curl -v -m 2 www.google.com
```

I want to see the response from the API. For the external request, I want to see a line with `Trying` and an IP address before the timeout. That way I know `curl` resolved the name and at least got as far as trying to connect.

## All I Had to Do Was Change `get` to `delete`

This last one drove me a little crazy. I had to delete all the ConfigMaps labeled `purpose=expired` in the `pine-project2` namespace. I knew exactly how to list them.

```bash
k -n pine-project2 get cm -l purpose=expired
```

OK, so how do I delete them all in one go?

```bash
k -n pine-project2 delete cm -l purpose=expired
```

Yep. The `-l` selector works with [`kubectl delete`](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_delete/), too. I’d already typed practically the whole command! :D

I’d still recommend that first step, though. Before you hit Enter on the `delete` command, use `get` to make sure the selector picks out exactly the ConfigMaps you want to delete.

## What’s Next?

When I started writing these posts, I thought my notes might come in handy for someone else, too. If you’ve made it this far, I hope they have.

That wraps up the series, but I plan to keep it up to date and make the exercises easier to find and work through on your own. For instance, I’d like to show both versions of the sidecar in the multi-container Pod chapter so you can try changing the startup order and see what happens.

And if you’re working through one of the exercises and notice I’ve left out an `-f`, let me know!

Good luck with your prep!
