/* What the C files of tests/abi need of Apple's pthread.h (README.md). */
typedef void *pthread_t;
int pthread_create(pthread_t *, const void *, void *(*)(void *), void *);
int pthread_join(pthread_t, void **);
