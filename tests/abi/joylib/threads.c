/* Calls threads.joy from eight threads (tests/abi/check_so.joy). */
#include <pthread.h>
#include <stdio.h>

long long churn(long long n, long long mark);
long long argument_count(void);

static void *work(void *mark) { return (void *)churn(200000, (long long)mark); }

int main(void) {
    pthread_t threads[8];
    long long bad = 0;
    printf("arguments: %lld\n", argument_count());
    for (long long i = 0; i < 8; i++) pthread_create(&threads[i], 0, work, (void *)(i + 1));
    for (int i = 0; i < 8; i++) {
        void *result;
        pthread_join(threads[i], &result);
        bad += (long long)result;
    }
    printf("bad blocks: %lld\n", bad);
    return 0;
}
