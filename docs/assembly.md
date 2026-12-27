# Assembly

Most programs never need assembly. `std/simd` and `#vector` give the vector instructions of the processor in plain Joy, and they work on every target. Assembly is for the rest: an instruction that Joy has no name for, or a loop where each cycle counts.

## An example

`#asm` stands before the body of a procedure and has its instructions for one processor. This one adds the numbers of a list with carry, which plain Joy cannot do in one instruction:

```joy
// a += b, for numbers of n words of 64 bits. Gives the last carry.
add_words :: (a: *u64, b: *u64, n: s64) -> u64
#asm x64 {
    word: u64;
    i: s64;
    xor eax, eax;               // the result, and no carry yet
    xor u32 i, u32 i;
again:
    mov word, [b + i*8];
    adc [a + i*8], word;
    lea i, [i + 1];             // lea and dec keep the carry
    dec n;
    jnz again;
    adc rax, rax;
}
#asm arm64 {
    x: u64;
    y: u64;
    adds xzr, xzr, xzr;         // no carry
again:
    ldr x, [a];
    ldr y, [b], 8;
    adcs x, x, y;
    str x, [a], 8;
    sub n, n, 1;
    cbnz n, again;
    adc x0, xzr, xzr;
}
#wrap {
    carry: u64 = 0;
    for i in 0..<n {
        t := a[i] + carry;
        carry = cast(u64) (t < carry);
        a[i] = t + b[i];
        carry += cast(u64) (a[i] < t);
    }
    return carry;
}

main :: () -> s64 {
    a: [2]u64;
    b: [2]u64;
    a[0] = 0xFFFFFFFFFFFFFFFF;
    b[0] = 1;
    print("% % %\n", add_words(*a[0], *b[0], 2), a[0], a[1]);     // 0 0 1
    return 0;
}
```

The body at the end is always there. It runs on other processors, in `joyc run` and at compile time, and a test can compare the assembly with it.

## The rules

- A parameter is a register. So is each name that the block declares with a type, such as `word: u64;`. The compiler picks a register for each and saves what the caller needs.
- The names of the processor work too: `rax`, `xmm3`, `x9`, `v2`. The compiler never picks one that the block names.
- The result goes to `rax` or `xmm0` on x64, and to `x0` or `v0` on arm64.
- Parameters and the result are numbers, `bool`, enums, pointers or vectors of 16 bytes. Pass the address of anything else.
- The assembly cannot call a procedure or change the stack pointer.
- In a debug build a fault in the assembly has a stack trace with the line of the instruction, as everywhere else.

The rules in full are in the [language reference](language/spec.md), section 40.

## Operands

The order is that of the manuals of Intel and ARM: the result comes first.

| Operand | x64 | arm64 |
|---|---|---|
| A register | `n`, `rcx`, `xmm1` | `n`, `x9`, `v1` |
| A part of a register | `u32 n`, `ecx` | `u32 n`, `w9` |
| A number | `12`, `SIZE * 2`, `size_of(T)` | the same |
| Memory | `[p]`, `[p + 8]`, `[p + i*4 + 8]` | `[p]`, `[p + 8]`, `[p + i*4]` |
| Memory of a size | `u32 [p]`, `F32x4 [p]` | the name of the instruction says it: `ldrb` |
| Memory, then a step | | `ldr x, [p], 8` |
| A shifted register | | `add a, b, c, lsl 3` |
| A vector with its elements | the name says it: `addps` | `fadd c, a, b`, `fadd F32x4 v0, a, b` |
| An element | | `v[2]` |
| Several vectors | | `{a, b}` |
| A condition | the name says it: `jne` | `b.ne again`, `csel a, b, c, ne` |

`F32x4` is any name for `#vector [4]f32`. On arm64 the type of a vector has the place of `.4s` in the manual: `fadd v0.4s, v1.4s, v2.4s` is `fadd F32x4 v0, F32x4 v1, F32x4 v2`, or `fadd c, a, b` when these names have the type.

## Which processor runs the program

The compiler takes every instruction below in every build. A program that uses one that not every processor has must ask the processor first. For x64 those are all after SSE2, for example `popcnt`, `pshufb` and every name with a `v` at its start. `std/cpu` has the answer:

```joy run
cpu :: #import "std/cpu";

// The number of bits of x that are 1.
bits_plain :: (x: u64) -> u64 {
    n: u64 = 0;
    rest := x;
    while rest != 0 {
        rest = rest & (rest - 1);
        n += 1;
    }
    return n;
}

bits_fast :: (x: u64) -> u64
#asm x64 { popcnt rax, x; }
{ return bits_plain(x); }

bits :: (x: u64) -> u64 {
    if cpu.has(.POPCNT) { return bits_fast(x); }
    return bits_plain(x);
}

main :: () -> s64 {
    print("%\n", bits(255));       // 8
    return 0;
}
```

## Instructions of x64

Those of SSE and later are also there with a `v` before the name. These forms need AVX, and they have a register for the result: `addps a, b` changes `a`, and `vaddps c, a, b` does not.

### Integers

```text
add or adc sbb and sub xor xadd cmpxchg xchg cmp test mov lea movzx movsx movsxd rol ror rcl rcr shl
sal shr sar not neg inc dec mul imul div idiv shld shrd cmpxchg8b cmpxchg16b movnti prefetchnta
prefetcht0 prefetcht1 prefetcht2 prefetchw clflush clflushopt ldmxcsr stmxcsr cbw cwde cdqe cwd cdq
cqo nop pause clc stc cmc cld lahf sahf ud2 cpuid rdtsc rdtscp xgetbv lfence mfence sfence movsb
movsw movsd movsq stosb stosw stosd stosq lodsb lodsw lodsd lodsq scasb scasw scasd scasq cmpsb
cmpsw cmpsd cmpsq vzeroupper vzeroall ret
```

### Jumps and conditions

```text
jmp jo jno jb jc jnae jae jnb jnc je jz jne jnz jbe jna ja jnbe js jns jp jpe jnp jpo jl jnge jge
jnl jle jng jg jnle seto setno setb setc setnae setae setnb setnc sete setz setne setnz setbe setna
seta setnbe sets setns setp setpe setnp setpo setl setnge setge setnl setle setng setg setnle cmovo
cmovno cmovb cmovc cmovnae cmovae cmovnb cmovnc cmove cmovz cmovne cmovnz cmovbe cmovna cmova
cmovnbe cmovs cmovns cmovp cmovpe cmovnp cmovpo cmovl cmovnge cmovge cmovnl cmovle cmovng cmovg
cmovnle
```

### Single bits, checksums, SHA

```text
bt bts btr btc bsf bsr popcnt tzcnt lzcnt bswap movbe adcx adox andn bzhi bextr blsr blsmsk blsi
shlx sarx shrx pdep mulx pext rorx crc32 rdrand rdseed sha1nexte sha1msg1 sha1msg2 sha256rnds2
sha256msg1 sha256msg2 sha1rnds4
```

### Floats

```text
unpcklps unpckhps andps andnps orps xorps addps mulps subps minps divps maxps unpcklpd unpckhpd
andpd andnpd orpd xorpd addpd mulpd subpd minpd divpd maxpd haddpd hsubpd addsubpd haddps hsubps
addsubps sqrtss rsqrtss rcpss addss mulss cvtss2sd subss minss divss maxss sqrtsd addsd mulsd
cvtsd2ss subsd minsd divsd maxsd sqrtps rsqrtps rcpps cvtdq2ps sqrtpd cvtps2dq cvttps2dq cvtps2pd
cvtdq2pd cvtpd2ps cvttpd2dq cvtpd2dq cvtsi2ss cvtsi2sd cvttss2si cvtss2si cvttsd2si cvtsd2si ucomiss
comiss ucomisd comisd cmpps shufps cmppd shufpd cmpss cmpsd roundps roundpd roundss insertps roundsd
blendps blendpd dpps dppd blendvps blendvpd vblendvps vblendvpd
```

### Moves of vectors and floats

```text
movups movaps movupd movapd movdqa movsldup movshdup movdqu movddup vmovddup lddqu movss movsd
movlps movhps movlpd movhpd movhlps movlhps movmskps movmskpd pmovmskb movntps movntpd movntdq
movntdqa movd movq pextrb pextrw pextrd extractps pextrq pinsrb pinsrw pinsrd pinsrq
```

### Vectors of integers, SSE2

```text
punpcklbw punpcklwd punpckldq packsswb pcmpgtb pcmpgtw pcmpgtd packuswb punpckhbw punpckhwd
punpckhdq packssdw punpcklqdq punpckhqdq pcmpeqb pcmpeqw pcmpeqd paddq pmullw psubusb psubusw pminub
pand paddusb paddusw pmaxub pandn pavgb pavgw pmulhuw pmulhw psubsb psubsw pminsw por paddsb paddsw
pmaxsw pxor pmuludq pmaddwd psadbw psubb psubw psubd psubq paddb paddw paddd psrlw psrld psrlq psraw
psrad psllw pslld psllq psrldq pslldq vpsrlw vpsraw vpsllw vpsrld vpsrad vpslld vpsrlq vpsrldq
vpsllq vpslldq pshufd pshufhw pshuflw
```

### Vectors of integers, SSSE3 to SSE4.2, AES

```text
pshufb phaddw phaddd phaddsw pmaddubsw phsubw phsubd phsubsw psignb psignw psignd pmulhrsw pmuldq
pcmpeqq packusdw pcmpgtq pminsb pminsd pminuw pminud pmaxsb pmaxsd pmaxuw pmaxud pmulld ptest pabsb
pabsw pabsd phminposuw aesimc pmovsxbw pmovsxwd pmovsxdq pmovzxbw pmovzxwd pmovzxdq pmovsxbd
pmovsxwq pmovzxbd pmovzxwq pmovsxbq pmovzxbq pblendw palignr mpsadbw pclmulqdq pblendvb vpblendvb
aesenc aesenclast aesdec aesdeclast pcmpestrm pcmpestri pcmpistrm pcmpistri aeskeygenassist
```

### AVX, AVX2 and F16C only

```text
vpbroadcastb vpbroadcastw vbroadcastss vpbroadcastd vpbroadcastq vbroadcastsd vbroadcastf128
vbroadcasti128 vinsertf128 vinserti128 vextractf128 vextracti128 vperm2f128 vperm2i128 vpermps
vpermd vpermq vpermpd vpermilps vpermilpd vpsrlvd vpsravd vpsllvd vpsrlvq vpsllvq vpblendd vtestps
vtestpd vmaskmovps vmaskmovpd vpmaskmovd vpmaskmovq vcvtph2ps vcvtps2ph
```

### FMA

```text
vfmaddsub132ps vfmsubadd132ps vfmadd132ps vfmsub132ps vfnmadd132ps vfnmsub132ps vfmaddsub213ps
vfmsubadd213ps vfmadd213ps vfmsub213ps vfnmadd213ps vfnmsub213ps vfmaddsub231ps vfmsubadd231ps
vfmadd231ps vfmsub231ps vfnmadd231ps vfnmsub231ps vfmaddsub132pd vfmsubadd132pd vfmadd132pd
vfmsub132pd vfnmadd132pd vfnmsub132pd vfmaddsub213pd vfmsubadd213pd vfmadd213pd vfmsub213pd
vfnmadd213pd vfnmsub213pd vfmaddsub231pd vfmsubadd231pd vfmadd231pd vfmsub231pd vfnmadd231pd
vfnmsub231pd vfmadd132ss vfmsub132ss vfnmadd132ss vfnmsub132ss vfmadd213ss vfmsub213ss vfnmadd213ss
vfnmsub213ss vfmadd231ss vfmsub231ss vfnmadd231ss vfnmsub231ss vfmadd132sd vfmsub132sd vfnmadd132sd
vfnmsub132sd vfmadd213sd vfmsub213sd vfnmadd213sd vfnmsub213sd vfmadd231sd vfmsub231sd vfnmadd231sd
vfnmsub231sd
```

## Instructions of arm64

Where an instruction uses half of a vector, there is also one for the upper half, with a `2` after its name: `uaddl` and `uaddl2`.

### Integers

```text
add sub adds subs and bic orr orn eor eon ands bics cmp cmn tst neg negs mvn mov ngc ngcs movz movn
movk adc adcs sbc sbcs udiv sdiv mul mneg lsl lsr asr ror madd msub smull umull smnegl umnegl smaddl
smsubl umaddl umsubl smulh umulh extr ubfx sbfx bfxil ubfiz sbfiz bfi sxtb sxth uxtb uxth rev sxtw
rev32 rbit rev16 clz cls crc32b crc32h crc32w crc32cb crc32ch crc32cw crc32x crc32cx
```

### Jumps, conditions and barriers

```text
csel csinc csinv csneg cset csetm cinc cinv cneg ccmp ccmn b cbz cbnz tbz tbnz ret nop yield wfe wfi
sev sevl isb clrex dmb dsb brk
```

### Loads and stores

```text
ldr str ldrb strb ldrsb ldrh strh ldrsh ldrsw prfm ldp stp ldpsw ld1 st1 ld2 st2 ld3 st3 ld4 st4
ld1r ld2r ld3r ld4r
```

### Memory that several threads use

```text
ldar stlr ldxr ldaxr ldapr ldarb stlrb ldxrb ldaxrb ldaprb ldarh stlrh ldxrh ldaxrh ldaprh stxr
stlxr stxrb stlxrb stxrh stlxrh ldxp ldaxp stxp stlxp ldadd ldadda ldaddl ldaddal ldclr ldclra
ldclrl ldclral ldeor ldeora ldeorl ldeoral ldset ldseta ldsetl ldsetal ldsmax ldsmaxal ldsmin
ldsminal ldumax ldumaxal ldumin lduminal swp swpa swpl swpal cas casa casl casal ldaddb ldaddalb
ldclralb ldeoralb ldsetalb swpb swpalb casb casalb ldaddh ldaddalh ldclralh ldeoralh ldsetalh swph
swpalh cash casalh
```

### Floats

```text
fmul fdiv fadd fsub fmax fmin fmaxnm fminnm fnmul fmov fabs fneg fsqrt frintn frintp frintm frintz
frinta frintx frinti fmadd fmsub fnmadd fnmsub fcmp fcmpe fcsel fccmp fccmpe fcvt fcvtns fcvtnu
fcvtas fcvtau fcvtps fcvtpu fcvtms fcvtmu fcvtzs fcvtzu scvtf ucvtf
```

### Vectors of integers

```text
and bic orr orn eor bsl bit bif mov mvn not ext tbl tbx add sub addp cmeq cmge cmgt cmhi cmhs cmtst
sshl ushl srshl urshl sqshl uqshl sqrshl uqrshl sqadd uqadd sqsub uqsub zip1 zip2 uzp1 uzp2 trn1
trn2 mul mla mls smax smin umax umin smaxp sminp umaxp uminp sabd uabd saba uaba shadd uhadd shsub
uhsub srhadd urhadd pmul sqdmulh sqrdmulh abs neg sqabs sqneg suqadd usqadd cls clz rev64 rev32
rev16 cnt rbit cmle cmlt sshr ushr ssra usra srshr urshr srsra ursra sri shl sli sqshlu movi
```

### Elements of different sizes, and sums of a vector

```text
saddl uaddl ssubl usubl sabdl uabdl sabal uabal smull umull smlal umlal smlsl umlsl sqdmull sqdmlal
sqdmlsl pmull saddw uaddw ssubw usubw addhn raddhn subhn rsubhn xtn sqxtn uqxtn sqxtun sxtl uxtl
sshll ushll shrn rshrn sqshrn sqrshrn uqshrn uqrshrn sqshrun sqrshrun saddlp uaddlp sadalp uadalp
addv smaxv sminv umaxv uminv saddlv uaddlv addp sdot udot usdot smmla ummla usmmla
```

### Single elements

```text
dup ins mov umov smov mul mla mls sqdmulh sqrdmulh smull umull smlal umlal smlsl umlsl sqdmull fmla
fmls fmul fmulx
```

### Vectors of floats

```text
fadd fsub fmul fdiv fmax fmin fmaxnm fminnm fmla fmls fabd fmulx faddp fmaxp fminp fmaxnmp fminnmp
fcmeq fcmge fcmgt facge facgt frecps frsqrts fabs fneg fsqrt frintn frintp frintm frintz frinta
frintx frinti frecpe frsqrte scvtf ucvtf fcvtns fcvtnu fcvtps fcvtpu fcvtms fcvtmu fcvtzs fcvtzu
fcvtas fcvtau fcmle fcmlt fcvtl fcvtn fmaxv fminv fmaxnmv fminnmv
```

### AES, SHA and Keccak

```text
aese aesd aesmc aesimc sha1c sha1p sha1m sha1h sha1su0 sha256su1 sha1su1 sha256su0 sha256h sha256h2
sha512h sha512h2 sha512su1 rax1 sha512su0 eor3 bcax xar
```
