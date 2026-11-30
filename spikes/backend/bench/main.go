// Outil de mesure de charge : debit et temps de reponse d'un serveur HTTP.
package main

import (
	"bytes"
	"flag"
	"fmt"
	"io"
	"net/http"
	"sort"
	"sync"
	"time"
)

func main() {
	url := flag.String("url", "", "")
	method := flag.String("method", "GET", "")
	body := flag.String("body", "", "")
	conc := flag.Int("c", 50, "")
	dur := flag.Duration("d", 10*time.Second, "")
	flag.Parse()
	tr := &http.Transport{MaxIdleConnsPerHost: *conc}
	client := &http.Client{Transport: tr, Timeout: 5 * time.Second}
	var mu sync.Mutex
	var lat []time.Duration
	errs := 0
	end := time.Now().Add(*dur)
	var wg sync.WaitGroup
	for i := 0; i < *conc; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			local := []time.Duration{}
			e := 0
			for time.Now().Before(end) {
				req, _ := http.NewRequest(*method, *url, bytes.NewBufferString(*body))
				req.Header.Set("Content-Type", "application/json")
				t := time.Now()
				resp, err := client.Do(req)
				if err != nil {
					e++
					continue
				}
				io.Copy(io.Discard, resp.Body)
				resp.Body.Close()
				local = append(local, time.Since(t))
			}
			mu.Lock()
			lat = append(lat, local...)
			errs += e
			mu.Unlock()
		}()
	}
	wg.Wait()
	if len(lat) == 0 {
		fmt.Printf("aucune reponse, %d erreurs\n", errs)
		return
	}
	sort.Slice(lat, func(i, j int) bool { return lat[i] < lat[j] })
	p := func(q float64) float64 { return float64(lat[int(float64(len(lat)-1)*q)].Microseconds()) / 1000 }
	fmt.Printf("%.0f req/s  p50=%.2fms  p99=%.2fms  errors=%d\n", float64(len(lat))/dur.Seconds(), p(0.5), p(0.99), errs)
}
